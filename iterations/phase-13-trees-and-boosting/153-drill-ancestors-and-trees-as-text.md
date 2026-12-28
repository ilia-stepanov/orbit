# 153 · Drill: ancestors and trees as text

`ML` · `Drill` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** write, against the clock, the two tree tasks that interviewers ask again and again after "read a tree level by level": find the **lowest common ancestor** of two nodes (in any binary tree, with pointers up to the parent, and in a binary search tree), and write a tree into **one line of text** and read it back without losing its shape. Say the time and memory of each answer out loud, then see on this server what breaks when a tree is 100,000 levels deep, how big each text form is, and where Orbit already keeps trees as text: the made-up category tree of the shop and the decision trees of this phase.

**You will learn:** what the lowest common ancestor is, and why a node counts as its own ancestor; the brute force with two paths from the root; the one-pass recursion and its three cases, traced step by step; why that recursion gives a wrong answer when one node is missing, and the version that counts what it found; with parent pointers, climbing into a set, and the trick of two pointers that swap starts, the same as "where do two linked lists meet?"; in a binary search tree, walking down once by the order of the values, and why its cost is the height of the tree; serialization with preorder and a null marker, and why a tree of n nodes always has n + 1 markers; reading the text back with one shared iterator; why preorder without markers loses the shape, and the two cases where less is enough; the level-order format of LeetCode and the array form that explodes on thin trees; values that contain the separator: escaping, quoting, and a length in front; what a tree 100,000 levels deep does to recursion and to Python's `json` module, measured; how scikit-learn stores a fitted decision tree, and how the shop's category tree fits in one line.

**Words you need first:**

- **Tree, parent, root, leaf:** things inside things, like folders inside folders. The **parent** of an item is the one it sits in directly; the **root** is the top item, with no parent; a **leaf** has nothing inside it ('CTEs, subqueries and views', which made up a category tree for the shop).
- **Recursion, call stack:** a function that calls itself on a smaller input. Every call waits for the calls it made; the waiting calls form the **call stack**, and Python stops at 1,000 of them by default with a `RecursionError` ('Drill: did you mean? Edit distance').
- **Big O, height:** how the work grows with the size of the input: O(n) grows like the number of items n, O(log n) by one step each time n doubles ('How fast is your code?'). The **height** h of a tree is the number of steps on its longest path from the root down.
- **Set, hashable:** a Python **set** answers "is x in it?" in about the same short time for ten items or a million; its items must be **hashable**, values that never change ('Drill: count things with Python').
- **Stack, linked list, two pointers:** a **stack** is a pile, last in first out, a Python list with `append` and `pop()` ('Drill: intervals and stacks in Python'); a **linked list** is a chain of nodes, each pointing to the next; **two pointers** walk through a structure at the same time ('Drill: an LRU cache').
- **Iterator, `next()`:** `next(it)` gives the next value of an iterator, and each value comes out once ('Generators, decorators and context managers').
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers. `uv run pytest FOLDER` runs the tests of one folder (`uv` is the tool that runs Python with the project's packages).

> **From Priya, head of the shop:** When a shopper looks at a blender and then at a frying pan, the "more like this" row should show the nearest category that holds both, Kitchen, and not the whole shop. And our app downloads the category menu as one line of text: after the last release, a category showed up in the wrong place, because the text kept the names but not who sits inside whom. Can you write both properly, so that the nearest shared category is always right and the menu always comes back with the same shape?

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill five gaps against the clock, run the file and the measurements | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the tools this page uses: recursion and its limit ('Drill: did you mean? Edit distance', 'How fast is your code?'), the category tree and its closure table ('CTEs, subqueries and views', 'Many-to-many and hierarchies'), two pointers on a linked list ('Drill: an LRU cache'), sets, stacks and iterators ('Drill: count things with Python', 'Drill: intervals and stacks in Python', 'Generators, decorators and context managers'); two come from further back ('Drill: binary search without mistakes', 'Python traps that interviewers love'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 153` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **tree** is a set of items inside items, like folders inside folders; a **node** is one item of it; **recursion** is a function that calls itself.

**1.** *(review: 'Drill: did you mean? Edit distance')* The recursion with a memo (a dictionary of the answers already computed) worked for two words of 450 letters and stopped with a `RecursionError` at 500. Why?

- A. Every call waits for the calls it made; the waiting calls pile up on the call stack, and Python stops at 1,000 of them by default; the deepest chain of waiting calls was about as long as the two words together
- B. The memo dictionary ran out of memory at 500 letters
- C. Python allows at most 500 different arguments for a function with a memo
- D. The words of 500 letters contained letters that the function did not know

**Your answer:**

**2.** *(review: 'How fast is your code?')* Merge sort calls itself twice, each time on half of the list, and does O(n) work besides (merging the two sorted halves). How does it grow?

- A. O(n)
- B. O(2ⁿ)
- C. O(n log n)
- D. O(n²)

**Your answer:**

**3.** *(review: 'CTEs, subqueries and views')* In the made-up category tree, a recursive query walks **up** from `small_appliances`, with the step "the parent of the row found last time". What does it find, and why does it stop?

- A. All 97 categories, because a recursive query always reads the whole table
- B. `appliances`, `kitchen`, `home` and `all`, and then nothing more, because the root `all` has no parent
- C. Only `appliances`, because a recursive step runs once
- D. It never stops: walking up a tree is a loop

**Your answer:**

**4.** *(review: 'Many-to-many and hierarchies')* What does one row of the **closure table** `star.category_closure` say, and is an item paired with itself?

- A. One row per category with the name of its parent, and no row for an item with itself
- B. One row per department with the list of its categories
- C. One row per pair of categories that share a parent
- D. One row per pair (ancestor, descendant) with the number of steps between them, and every item also has a row with itself, 0 steps

**Your answer:**

**5.** *(review: 'Drill: an LRU cache')* To find out whether a linked list has a cycle (its last node points back into the middle), Floyd's "tortoise and hare" moves one pointer one node per step and another two nodes per step. What does it buy over remembering every node seen in a set?

- A. It also finds the length of the list for free
- B. It works on lists without a head
- C. It is faster by a factor of n
- D. The same O(n) time with O(1) extra memory, instead of O(n) memory for the set

**Your answer:**

**6.** *(review: 'Drill: count things with Python')* Why can the tuple `(318, 353)` be a key of a dictionary, while the list `[318, 353]` cannot?

- A. Tuples are faster to compare
- B. Lists can only hold texts
- C. A key must be hashable: it must never change, and a tuple cannot change, while changing a list would change its hash and lose it in the dictionary
- D. Dictionaries accept only keys with two numbers

**Your answer:**

**7.** *(review: 'Drill: intervals and stacks in Python')* A Python list is used as a stack. What do `append(x)` and `pop()` cost, and why should you not use `pop(0)`?

- A. All three cost O(n), because a list copies itself
- B. `append` and `pop()` work at the end of the list, amortized O(1) (one step each on average); `pop(0)` takes the first item and moves every other item one place, O(n)
- C. `pop(0)` is the fastest, because the first item is found first
- D. `pop()` without a position raises an error

**Your answer:**

**8.** *(review: 'Drill: binary search without mistakes')* How many rounds does binary search need, at most, to find a value among the 7,688,947 sorted rides of January 2019?

- A. 3
- B. 12
- C. 23
- D. 3,844,474

**Your answer:**

**9.** *(review: 'Generators, decorators and context managers')* `it = iter(["1", "#", "#"])` (an iterator over three texts). After three calls of `next(it)`, what does a fourth `next(it)` do?

- A. It starts again at `"1"`
- B. It returns None
- C. It returns the last value, `"#"`, again
- D. It raises `StopIteration`, the exception that means "no more values"; `next(it, default)` would give the default instead

**Your answer:**

**10.** *(review: 'Python traps that interviewers love')* A helper is written `def collect(node, out=[]):` and appends every value of a tree to `out`. It is called once on a tree with values 1, 2 and once on a tree with value 9, without passing `out`. What does the second call return?

- A. `[1, 2, 9]`: the default list is made once, when the `def` line runs, and every call that does not pass `out` shares it; the fix is `out=None` and a new list inside
- B. `[9]`
- C. `[9, 1, 2]`
- D. An error, because a default value cannot be a list

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Trees in two minutes first, then the lowest common ancestor three ways and in a search tree, then trees as text, and last what deep trees break and where Orbit keeps trees as text. The routine of a coding round (restate, clarify, examples and edge cases, plan out loud, code, test) is the one from 'Drill: two numbers that add up'. Reading a tree level by level, and the other walks through a tree, are the subject of 'Drill: trees level by level'; this page explains what it needs on its own. Every new word is explained the first time it appears. All the measurements come from [`measure_trees.py`](../../labs/153-drill-ancestors-and-trees-as-text/measure_trees.py), collected in [`results.md`](../../labs/153-drill-ancestors-and-trees-as-text/results.md).

### 1. Binary trees in two minutes

A **binary tree** is a tree in which every node has at most two children, a **left child** and a **right child**. Each node holds a value. A node with its children, their children and so on down is a **subtree**. The **depth** of a node is the number of steps from the root down to it; the **height** of the tree is the largest depth.

In Python a node is a small object. The practice file has its own:

```python
class TreeNode:
    __slots__ = ("left", "parent", "right", "val")  # four fixed fields: smaller in memory

    def __init__(self, val, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right
        self.parent = None  # a pointer up; None for the root
```

The `parent` field is a **parent pointer**: an arrow from a node up to its parent. LeetCode (the best-known site of interview puzzles) leaves it out in most tree tasks and adds it in some; part 3 uses it.

Interview tasks write a tree as a list, **level by level**, from left to right, with `None` (`null` on LeetCode) where a child is missing, and only for nodes that exist. `[3, 5, 1, 6, 2, 0, 8, None, None, 7, 4]` is the example tree of LeetCode's lowest-common-ancestor task, and of this page:

```
            3
         /     \
        5       1
       / \     / \
      6   2   0   8
         / \
        7   4
```

Read the list: 3 is the root; its children are 5 and 1; the children of 5 are 6 and 2; of 1, 0 and 8; 6 has none (the two `None`s); 7 and 4 belong to 2. The practice file's `build()` turns such a list into nodes, and `to_list()` turns nodes back into the list.

**Recursion on trees.** A tree is made of smaller trees: the left subtree and the right subtree of a node are trees too. So many tree functions have the same shape: answer for the empty tree (`None`), and otherwise ask the left subtree, ask the right subtree, and combine. Each call waits for the calls it made, so a recursion keeps up to h + 1 calls waiting at the same time: that is its memory, **O(h)**. For a bushy tree h is small (37 for our tree of 100,000 random values, part 4); for a tree that is one long line it is n − 1, and Python's limit of 1,000 waiting calls is reached long before (part 10).

### 2. The lowest common ancestor, and the one-pass recursion

An **ancestor** of a node is the node itself, its parent, its parent's parent, and so on up to the root. Counting the node as its own ancestor is the usual convention; Wikipedia's definition says "we define each node to be a descendant of itself", and LeetCode's task uses the same rule. The **lowest common ancestor** (LCA) of two nodes p and q is the deepest node that is an ancestor of both. In a family tree: the closest relative that two cousins both descend from, their shared grandparent, and not a great-great-grandparent. In the example tree:

| p, q | LCA | Why |
|---|---|---|
| 5, 1 | 3 | 5 is on the left of 3, 1 on its right |
| 5, 4 | 5 | 4 is below 5, and 5 is its own ancestor |
| 6, 4 | 5 | 6 is on the left of 5, 4 on its right (below 2) |
| 7, 8 | 3 | they meet only at the root |

**Clarify first:** are both nodes surely in the tree (part 5 is the case where not)? Are p and q nodes or values (values can repeat, nodes cannot)? Is there a parent pointer (part 3)? Is it a search tree (part 4)?

**The brute force.** Write the path from the root down to p, and the path from the root down to q, then walk along both: the last node they share is the answer. For 6 and 4: [3, 5, 6] and [3, 5, 2, 4] share 3 and 5, so the answer is 5. Finding a path costs a search of the whole tree, O(n) time, and the paths take O(h) memory. That is already linear; the recursion below does it in one walk, without storing paths.

**The one-pass recursion** (LeetCode 236, *Lowest Common Ancestor of a Binary Tree*). Each call answers one question: "what is below this node?"

```python
def lca(root, p, q):
    if root is None or root is p or root is q:
        return root  # an empty subtree, or one of the two nodes itself
    left = lca(root.left, p, q)
    right = lca(root.right, p, q)
    if left is not None and right is not None:
        return root  # p on one side, q on the other: this node is the split point
    return left if left is not None else right  # pass up what was found (or None)
```

Three cases, read out loud:

1. **Nothing below:** both answers are None, return None.
2. **One of them below** (or the node is one of them): return that node, so the caller knows it is down here.
3. **One on each side:** p came up from the left and q from the right (or the other way). No deeper node holds both, so this node is the answer, and it is passed up unchanged by every call above.

**Trace, p = 5, q = 4.** The call at 3 asks the left: the call at 5 sees that 5 is p and returns 5 at once, **without looking below it**. The call at 3 asks the right: 1 asks 0 and 8, which find nothing, so 1 returns None. At 3, left = 5 and right = None: return 5. Correct: 4 is below 5, and 5 is its own ancestor. Stopping at p is safe only because q is surely somewhere: either below p (then p is the answer) or elsewhere (then the other side brings it up).

**Trace, p = 5, q = 1.** The left of 3 brings 5, the right brings 1: both are not None, so 3 is the answer.

**Compare nodes with `is`, not values with `==`.** Two different nodes can hold the same value; the question is about nodes. The tests check this with a tree that has two 7s.

**Complexity, said out loud:** "Every node is visited at most once: O(n) time. The waiting calls take O(h) memory, from O(log n) for a bushy tree to O(n) for a chain."

### 3. With parent pointers: a set, or two pointers that swap starts

LeetCode 1650 (*Lowest Common Ancestor of a Binary Tree III*) gives every node a parent pointer and does not give the root. Now the question needs no search of the tree at all: the ancestors of a node are the nodes on its way up.

**Climb into a set.** Climb from p to the root and put every node into a set. Then climb from q: the first node that is in the set is the answer.

```python
def lca_with_parents(p, q):
    seen = set()
    while p is not None:  # climb from p, remembering every node
        seen.add(p)
        p = p.parent
    while q is not None:  # climb from q: the first remembered node is the answer
        if q in seen:
            return q
        q = q.parent
    return None  # p and q are in two different trees
```

Worked: from 7 the set is {7, 2, 5, 3}; climbing from 4, 4 is not in it, 2 is: the answer is 2. Time O(h), two climbs; memory O(h), the set. A node object can go into a set because it is hashable: by default Python hashes an object by its identity, so two nodes with the same value are still two different members.

**Two pointers, O(1) memory.** Read the parent pointers as two linked lists, p → ... → root and q → ... → root. They merge at the lowest common ancestor and share everything after it. That is the classic puzzle "where do two linked lists meet?" (LeetCode 160, *Intersection of Two Linked Lists*). Pointer a walks up from p; when it falls off the root (reaches None), it starts again at q. Pointer b walks up from q and restarts at p.

```python
def lca_two_pointers(p, q):
    a, b = p, q
    while a is not b:
        a = a.parent if a is not None else q
        b = b.parent if b is not None else p
    return a
```

**Why they meet at the right node.** Say p is x steps below the meeting node, q is y steps below it, and the meeting node is z steps below the root. Pointer a climbs x + z steps to the root, one more step to None, jumps to q (one step), and climbs y steps: x + z + 2 + y steps to the meeting node the second time round. Pointer b climbs y + z steps, one more to None, jumps to p, and climbs x: y + z + 2 + x, the same number. In the trace below, x = 1, y = 2, z = 1: both meet after 6 steps. Both arrive at the meeting node in the same step, and none earlier, because before that they are on different parts of the two lists. If p and q are in two different trees, both reach None in the same step, `a is not b` is false, and None comes back.

**Trace, p = 6, q = 4** (6's way up: 6, 5, 3; 4's: 4, 2, 5, 3):

| step | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| a | 6 | 5 | 3 | None | 4 | 2 | **5** |
| b | 4 | 2 | 5 | 3 | None | 6 | **5** |

A third way: climb from each node once to count its depth, then lift the deeper one until both are at the same depth, then climb both together until they are the same node. Also O(h) time and O(1) memory.

**On Orbit's category tree.** The made-up category tree of 'CTEs, subqueries and views' (97 categories: a root `all`, 6 departments, 19 groups, and the 71 real Olist categories as leaves) is not binary: a department holds up to 7 groups. Parent pointers do not care: the climb into a set works for any number of children. That is Priya's "more like this" row: the nearest category holding `small_appliances` (a blender) and `housewares` (a frying pan) is `kitchen`; with `furniture_decor` it is `home`; with `auto` it is the root `all`. Of the 2,485 pairs of real categories, 1,976 meet only at the root, 399 at a department, 100 at a group and 10 at the group `appliances`, which sits inside a group (lab part 8). The closure table of 'Many-to-many and hierarchies' stores exactly the ancestor sets of this part: one row per (ancestor, descendant) pair, an item with itself included; the nearest shared category is the shared ancestor with the fewest steps.

### 4. In a binary search tree: walk down once

A **binary search tree** (BST) is a binary tree in which, at every node, all values in the left subtree are smaller and all values in the right subtree are bigger. It is binary search ('Drill: binary search without mistakes') built into the shape: each step down throws away one side.

That order makes the lowest common ancestor easy (LeetCode 235): start at the root; if both values are smaller than the node, the answer is in the left subtree; if both are bigger, it is in the right one; otherwise the node lies between them (or is one of them), and no deeper node can hold both, so it is the answer.

```python
def lca_bst(root, p, q):
    small, big = sorted((p.val, q.val))
    node = root
    while node is not None:
        if big < node.val:  # both smaller: go left
            node = node.left
        elif small > node.val:  # both bigger: go right
            node = node.right
        else:  # between them, or equal to one of them: the split point
            return node
    return None
```

**Worked**, on `[6, 2, 8, 0, 4, 7, 9, None, None, 3, 5]`: for 3 and 5, at 6 both are smaller (go left), at 2 both are bigger (go right), at 4 they are on both sides: the answer is **4**. For 2 and 4: at 6 both smaller, at 2 one of them is 2: the answer is **2**.

**Complexity:** one step per level, **O(h) time, O(1) memory**, and no visit to the rest of the tree. Write it as a loop, not a recursion: the loop needs no call stack, and a test of the drill uses a search tree 5,000 levels deep.

**The height decides.** A search tree built from values in random order is bushy: our 100,000 random values gave a height of **37** (log₂ 100,000 is about 17: random insertions do not balance a tree perfectly, but they keep it within a small multiple of that). The same values inserted in sorted order give a chain, height **99,999**: every new value is bigger than all before, so it goes right every time. Measured on the random tree, time per question (lab part 3, medians of 5 runs):

| Way | Cost | Time per question |
|---|---|---|
| walk down by the order | O(h) | **0.39 µs** (10,000 questions) |
| climb with parent pointers and a set | O(h) | 2.38 µs (10,000 questions) |
| the one-pass recursion | O(n) | **14.04 ms** (100 questions) |

µs (a microsecond) is a millionth of a second, ms a thousandth. The walk down was about 36,000 times faster than the recursion (14.04 ms ÷ 0.39 µs), and all three gave the same answers. The recursion is not wrong; it ignores the order of the values, and so it may visit every node.

### 5. When a node may be missing

LeetCode 1644 (*Lowest Common Ancestor of a Binary Tree II*) asks the same, but p or q may not be in the tree; then the answer is None. The recursion of part 2 now gives a **wrong** answer: it stops at p without looking below, and it never learns that q was not found. The practice file asks it about node 6 and a node that holds the value 5 but is not in the tree: `lca()` says `TreeNode(6)`, a confident wrong answer.

Two fixes, both O(n):

- **Visit every node and count.** Walk the whole tree, children before their parent, and count how many of p and q you really met; return the result only if you met both (or one, if p is q). The ready `lca_maybe_missing()` does this, and says None for the stranger.
- **Check first.** Search the tree for p and for q (O(n)), and run the normal recursion only if both are there.

With parent pointers and no root, membership cannot be checked from the nodes alone: climb from each to its root and check that it is the root of your tree.

### 6. A tree as one line of text: preorder with a null marker

To **serialize** is to turn a structure in memory into text (or bytes) that can be saved to a file, sent over a network or stored in a cache; to **deserialize** is to turn that text back into the same structure. A **round trip** writes and reads back, and the result must equal the start. The task (LeetCode 297, *Serialize and Deserialize Binary Tree*) leaves the format to you; what matters is that the round trip keeps both the values and the **shape**: who is whose child, and on which side.

**The format: preorder with a null marker.** **Preorder** visits a node first, then its whole left subtree, then its whole right subtree. Write every value in that order, and write a **null marker**, here `#`, wherever a child is missing. Commas separate the tokens. For `[1, 2, 3, None, None, 4, 5]` (1 with children 2 and 3; 3 with children 4 and 5):

```
1,2,#,#,3,4,#,#,5,#,#
```

Read it: 1; its left subtree is 2, with two missing children; its right subtree is 3, whose left subtree is 4 with two missing children and whose right subtree is 5 with two missing children.

```python
NULL, SEP = "#", ","


def serialize(root):
    tokens = []

    def walk(node):
        if node is None:
            tokens.append(NULL)  # mark the missing child
            return
        tokens.append(str(node.val))  # the node first (preorder)...
        walk(node.left)  # ...then its whole left subtree...
        walk(node.right)  # ...then its whole right subtree

    walk(root)
    return SEP.join(tokens)
```

**How many markers? Always n + 1.** Every one of the n nodes has two places for children: 2n places. Every node except the root fills exactly one place, the one in its parent: n − 1 places are filled. So 2n − (n − 1) = **n + 1** places are empty, and each gets a `#`. Read it out loud: "two places per node, minus one filled place per node that is not the root". The example has 5 nodes and 6 markers; our tree of 100,000 nodes had 100,001 (lab part 4); the empty tree is a single `#`.

**Reading it back: one shared iterator.** Read the tokens in the same order they were written. Each call takes the next token: `#` means "no node here"; anything else is a node, and the tokens right after it are its whole left subtree, then its whole right subtree. The markers tell every call where its subtree ends, so no other information is needed.

```python
def deserialize(text):
    def build_next(tokens):
        token = next(tokens)
        if token == NULL:
            return None  # no node here
        node = TreeNode(int(token))
        node.left = build_next(tokens)  # the tokens right after a node: its left subtree...
        node.right = build_next(tokens)  # ...and then its right subtree
        return node

    return build_next(iter(text.split(SEP)))
```

`iter(...)` makes an iterator over the tokens, and every call shares it: a token taken by one call is gone for the others, so each call goes on exactly where the previous one stopped. (A position number would do the same, but it must be shared too: a `nonlocal` variable, or a list of one item.)

**Trace of `1,2,#,#,3,4,#,#,5,#,#`.** The first call reads 1 and asks for its left: that call reads 2, whose left reads `#` (None) and whose right reads `#` (None), so 2 is done. Back at 1, its right reads 3; 3's left reads 4, `#`, `#`; 3's right reads 5, `#`, `#`. Every token is used once.

**Complexity, both directions:** O(n) time (each token is written and read once) and O(n) memory for the text and the list of tokens, plus O(h) for the waiting calls. On a tree of 100,000 random values, writing took 38.24 ms and reading 141.55 ms with the versions of part 10 (lab part 2; reading is slower because it creates 100,000 objects).

**Check while reading.** A text from outside can be broken. A careful reader raises an error if the tokens run out before the tree is complete (`1,#`: a marker is missing) or if tokens are left over after it is complete (`1,#,#,#`). The ready `deserialize_iterative()` does both.

### 7. Why preorder without markers loses the shape

Without the markers, `[1, 2]` (2 is the left child) and `[1, None, 2]` (2 is the right child) both give `1,2`. From `1,2` nobody can tell which tree it was. With markers: `1,2,#,#,#` against `1,#,2,#,#`. That was Priya's broken menu: the names arrived, the places did not.

Less information is enough in two well-known cases:

- **A binary search tree:** the order of the values fixes the shape. The first value is the root, the smaller values that follow form its left subtree, the bigger ones its right subtree. So a search tree can be sent as its preorder values alone (LeetCode 449, and 1008 *Construct Binary Search Tree from Preorder Traversal*); the ready `bst_from_preorder()` rebuilds it in one pass with a stack, O(n). On our tree of 100,000 values, that text was 688,762 characters against 888,764 with markers (lab part 4).
- **Two orders together, with all values different:** preorder plus **inorder** (left subtree, node, right subtree) fix the tree (LeetCode 105): the first value of the preorder is the root, and its place in the inorder splits the inorder into the left and the right subtree. Inorder alone does not: every search tree of the same values has the same inorder, the sorted values. And with repeated values even two orders can be ambiguous: `[1, 1]` and `[1, None, 1]` have the same preorder and the same inorder.

### 8. Level order, the array form, and JSON

**Level order** writes the tree the way LeetCode lists it: level by level, `#` for a missing child, the markers at the end cut off. `[1, 2, 3, None, None, 4, 5]` becomes `1,2,3,#,#,4,5`. Reading it back uses a queue (a line where the first one in is the first one out): each node read takes the next two tokens as its children. It holds the same tokens as preorder in another order, so the size is almost the same: **888,736** characters against **888,764** for our tree of 100,000 values; the difference is the trailing markers it cuts (lab part 4).

**The array form** puts the root at place 0 and the children of place i at places 2i + 1 and 2i + 2, the way a heap is stored. It needs no markers for a complete tree, but a thin tree wastes places: in a chain of 30 nodes that always goes right, the deepest node sits at place 2³⁰ − 2, so the array needs **1,073,741,823 places for 30 nodes** (lab part 5). Do not offer it for a general tree.

**JSON** (the text format of objects in braces, 'Structured output') can write a tree as nested objects, `{"v": 1, "l": {...}, "r": null}`. It is readable and every language can parse it, but it repeats the field names in every node: **2,588,767** characters for our tree, almost three times the preorder (lab part 4). And it is nested as deep as the tree: Python's `json` module stopped with a `RecursionError` both writing and reading a chain of 100,000 nested objects (lab part 1).

### 9. Values that contain the separator

The format of part 6 works for numbers. If a value can contain the comma or the `#` (a category called "home, garden", a seller called "#1 sellers"), `"home, garden"` is cut into two tokens and the tree comes back wrong. Three standard fixes:

- **Escaping:** put a backslash before every special character inside a value (`home\, garden`) and before every backslash itself (`\\`); the reader treats a character after a backslash as plain text. JSON does this inside its strings: a quote is written `\"`.
- **Quoting:** put values in quotes, and double a quote inside a value, as CSV does ('Meet the data: load the shop into Postgres': a value in quotes may hold commas and line breaks).
- **A length in front:** write each value as its length, a colon, and the value: `12:home, garden`. The reader reads the digits up to the colon, then exactly that many characters, so nothing inside a value is ever taken for a separator, and no separator between tokens is needed at all. The marker `#` stays safe, because a value token always starts with a digit. The ready `serialize_text()` writes a root "home, garden" with children "#1 sellers" and "toys" as `12:home, garden10:#1 sellers##4:toys##`, and `deserialize_text()` reads it back.

Whatever you choose, test it with the nasty values: an empty value, a value that is only the separator, a value that looks like the marker. The drill's tests do.

### 10. Deep trees: recursion against a stack of your own

A tree is not always bushy. A search tree fed sorted values, a chain of replies in a forum, or a decision tree grown very deep can be thousands of levels deep. Measured on a chain of 100,000 nodes, each only a right child (lab part 1):

| On a chain of 100,000 nodes | Result |
|---|---|
| recursive `serialize`, recursive `lca` | `RecursionError` (Python's limit is 1,000 waiting calls) |
| `json.dumps` and `json.loads` of the same tree as nested objects | `RecursionError` |
| `serialize_iterative` (a list used as a stack) | 21.46 ms, 788,891 characters, 100,001 markers |
| `deserialize_iterative` | 111.10 ms, the same tree back |
| `lca_with_parents` (the deepest node and node 50,000) | 6.07 ms |

**The fix: a stack of your own.** A list used as a stack has no limit but memory. To write preorder with it: pop a node, write it, then push its right child **before** its left child, so that the left one comes off first.

```python
def serialize_iterative(root):
    tokens, stack = [], [root]
    while stack:
        node = stack.pop()
        if node is None:
            tokens.append(NULL)
            continue
        tokens.append(str(node.val))
        stack.append(node.right)  # pushed first, comes off second
        stack.append(node.left)
    return SEP.join(tokens)
```

It writes the same text as the recursion; the drill's tests compare them. Reading back without recursion keeps a stack of the nodes that still wait for a child, with which child comes next: each token fills the first free place, and a new node goes on top, because preorder writes its subtree next.

On a bushy tree, recursion is fine and about as fast: on the tree of 100,000 random values (height 37), the recursive writer took 28.26 ms and the stack 38.24 ms in the run quoted; across four runs the recursion took 28.3 to 41.7 ms and the stack 37.5 to 38.4 ms, so neither is reliably faster (lab part 2).

**Raising the limit** with `sys.setrecursionlimit(250_000)` let the recursive writer through the chain in a second process on our Python 3.12 (28.90 ms). Python's documentation warns that this "should be done with care, because a too-high limit can lead to a crash": the limit protects the C stack of the interpreter (the memory of the program that runs Python). In an interview, say: "recursion for clarity, an explicit stack when the depth is not bounded".

### 11. Where Orbit meets trees as text

- **The category menu.** The category tree is not binary, so there is no left or right to mark as missing. Instead each node writes how many children follow: preorder with child counts, `all:6,business:3,auto:0,security:2,...`. The whole tree of 97 categories takes **1,621 characters** in one line, and the ready `category_tree_from_text()` reads it back to the same parent of every category (practice step 4). Children are sorted by name, so the same tree always gives the same text, which makes two versions easy to compare. (Another common way for any number of children: a marker that closes a node's list of children, like a closing bracket.)
- **Decision trees.** The pages 'A decision tree: the best question' and 'Grow the tree, then stop it' build trees of yes-or-no questions; a fitted tree must be saved and loaded like any model. scikit-learn (the machine learning library of the course, version 1.10.0) stores a fitted tree as arrays: node i has its children at `children_left[i]` and `children_right[i]`, and **-1** marks a leaf, a null marker. In our run, a tree grown depth first (`max_depth=6`, 63 nodes, 32 leaves) was numbered exactly in **preorder**; a tree grown best first (`max_leaf_nodes=30`) was not (lab part 7). LightGBM, one of the libraries of 'XGBoost, LightGBM and CatBoost', has `dump_model()`, which gives every tree as nested JSON objects with the fields `left_child` and `right_child` (we checked the field names with lightgbm 4.7.0).

### Key terms

| Term | Meaning |
|---|---|
| **Binary tree** | A tree in which every node has at most two children, a left one and a right one |
| **Height (of a tree)** | The number of steps on the longest path from the root down; 37 for 100,000 random values in a search tree, 99,999 for a chain |
| **Ancestor** | A node itself, its parent, its parent's parent, up to the root; a node counts as its own ancestor |
| **Lowest common ancestor (LCA)** | The deepest node that is an ancestor of both of two nodes; in a family tree, the closest shared relative |
| **Parent pointer** | An arrow from a node up to its parent (None for the root); turns the way up into a linked list |
| **Intersection of two linked lists** | The node where two lists merge; two pointers that swap starts meet there after the same number of steps |
| **Binary search tree (BST)** | A binary tree with all smaller values on the left of every node and all bigger ones on the right; its LCA is found by walking down once, O(h) |
| **Serialization, deserialization** | Turning a structure in memory into text or bytes that can be saved or sent, and back into the same structure |
| **Round trip** | Serialize, then deserialize: the result must equal the start, shape included |
| **Preorder traversal** | Visiting a node first, then its whole left subtree, then its whole right subtree |
| **Inorder traversal** | Left subtree, then the node, then the right subtree; gives a search tree's values sorted |
| **Null marker** | A token, such as `#`, written where a child is missing; a tree of n nodes has n + 1 of them |
| **Level order (format)** | The tree written level by level, left to right, with markers for missing children: LeetCode's way |
| **Escaping, length prefix** | Two ways to let values contain the separator: a backslash before special characters, or the length of each value written in front of it |
| **Explicit stack** | A list used as a stack in place of recursion, so that a deep tree does not hit the recursion limit |

### Common mistakes

- Comparing values instead of nodes: two different nodes can hold the same value.
- Forgetting that a node is its own ancestor: lca(5, 4) is 5, not 3.
- Using the one-pass recursion when a node may be missing: it stops at p and answers p, confidently wrong.
- In a search tree, searching the whole tree (O(n)) instead of walking down by the order (O(h)); or walking down in a tree that is not a search tree.
- Writing the walk down as a recursion and meeting the recursion limit on a deep, badly balanced tree.
- Serializing without null markers: two shapes give the same text.
- Reading back with a position or a list of tokens that each call copies instead of sharing: every call starts again at the first token.
- Splitting on a separator that can appear inside a value; not testing with an empty value or a value that looks like the marker.
- Accepting broken text silently: not checking that the tokens neither run out early nor are left over.
- Using recursion, or nested JSON, for trees whose depth is not bounded; or raising the recursion limit without saying that it can crash.
- Offering the array form (children at 2i + 1 and 2i + 2) for a general tree: a thin tree needs 2ʰ places.

### Read more

- Wikipedia, [*Lowest common ancestor*](https://en.wikipedia.org/wiki/Lowest_common_ancestor): the definition, and faster methods when there are many questions on one tree.
- Wikipedia, [*Tree traversal*](https://en.wikipedia.org/wiki/Tree_traversal): preorder, inorder, postorder and level order, with and without recursion.
- Wikipedia, [*Serialization*](https://en.wikipedia.org/wiki/Serialization): what it is and the formats people use.
- Python documentation, [*sys.setrecursionlimit*](https://docs.python.org/3/library/sys.html#sys.setrecursionlimit): the limit and its warning.
- scikit-learn documentation, [*Understanding the decision tree structure*](https://scikit-learn.org/stable/auto_examples/tree/plot_unveil_tree_structure.html): `children_left`, `children_right` and the other arrays of a fitted tree.
- On LeetCode (search by name): *Lowest Common Ancestor of a Binary Tree* (236), *... of a Binary Search Tree* (235), *... of a Binary Tree II* (1644, nodes may be missing), *... of a Binary Tree III* (1650, parent pointers), *Intersection of Two Linked Lists* (160), *Serialize and Deserialize Binary Tree* (297), *Serialize and Deserialize BST* (449), *Construct Binary Tree from Preorder and Inorder Traversal* (105), *Construct Binary Search Tree from Preorder Traversal* (1008), *Serialize and Deserialize N-ary Tree* (428).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card and no database are needed: the category tree is read from its SQL file (`sql/017-ctes-subqueries-and-views/category_tree.sql`) as text.

This is a drill: you write the key lines yourself, against the clock. The task is the file [`gym/153-drill-ancestors-and-trees-as-text/task.py`](../../gym/153-drill-ancestors-and-trees-as-text/task.py), with five gaps marked `# YOUR CODE`, and its tests are in [`test_task.py`](../../gym/153-drill-ancestors-and-trees-as-text/test_task.py) next to it. The ready parts of the file: the class `TreeNode` (a node with a value, two children and a parent pointer), `build()` from a level-order list and `to_list()` back, `find()`, `same_tree()`, the two-pointer LCA, the LCA when a node may be missing, the versions with a stack of your own, the level-order form, the form for values with commas inside, `bst_from_preorder()`, the category tree, and `main()`. The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. Say the rules first (1 min)

Before you type, say out loud, as in an interview: "p and q are nodes, compared with `is`; a node is its own ancestor; for the first three gaps both nodes are in the tree; the search tree has all values different; the text form is preorder, `#` for a missing child, commas between, and values are whole numbers." Then name the cost you aim for: O(n) time and O(h) memory for the recursion; O(h) for the two climbs and for the walk down a search tree; O(n) for writing and reading the text.

### 2. Three ancestor gaps, against the clock (4 min)

Set a timer for four minutes. The gaps, each with its hint in the file:

1. `lca(root, p, q)`: the one-pass recursion, three cases (about 6 lines, theory part 2).
2. `lca_with_parents(p, q)`: climb from p into a set, then climb from q (about 7 lines, theory part 3).
3. `lca_bst(root, p, q)`: walk down by the order, as a **loop** (about 8 lines, theory part 4).

Run the tests of one gap at a time (`-k lca` runs only the tests whose name contains "lca"):

```bash
uv run pytest gym/153-drill-ancestors-and-trees-as-text -k lca
uv run pytest gym/153-drill-ancestors-and-trees-as-text -k parents
uv run pytest gym/153-drill-ancestors-and-trees-as-text -k bst
```

Besides the classic examples (with messages that name the edge you missed, such as "a node counts as its own ancestor"), each gap is compared on 2,000 random trees with a slow, clearly right answer: write both paths from the root, keep the last node they share. `lca_with_parents` must also return None for nodes of two different trees, and `lca_bst` must handle a search tree 5,000 levels deep, which a recursion cannot.

### 3. Two text gaps (3 min)

4. `serialize(root)`: the body of `walk(node)`, preorder with `#` (about 5 lines, theory part 6).
5. `deserialize(text)`: the body of `build_next(tokens)`, with the shared iterator (about 6 lines, theory part 6).

```bash
uv run pytest gym/153-drill-ancestors-and-trees-as-text -k serialize
uv run pytest gym/153-drill-ancestors-and-trees-as-text
```

`-k serialize` runs the tests of both gaps (their names contain "serialize"). They check the exact text of the example tree, the empty tree (`#`), a single node, `[1, 2]` against `[1, None, 2]`, that your text equals the one of the ready `serialize_iterative()`, and 2,000 random round trips with negative values, each with exactly n + 1 markers. Before you write anything, the whole folder says `25 failed, 5 passed` (the five that pass test the ready code). When all your lines are right: `30 passed`.

### 4. The answers, and the measurements (2 min)

Run the whole file:

```bash
uv run python gym/153-drill-ancestors-and-trees-as-text/task.py
```

With your lines filled in:

```
tree [3, 5, 1, 6, 2, 0, 8, None, None, 7, 4]
  lowest common ancestor of 5 and 1: [3, 3, 3]
  lowest common ancestor of 5 and 4: [5, 5, 5]
  lowest common ancestor of 6 and 4: [5, 5, 5]
  lowest common ancestor of 7 and 8: [3, 3, 3]
  with a node that is not in the tree: lca() says TreeNode(6), lca_maybe_missing() says None
  search tree: lowest common ancestor of 2 and 8: 6
  search tree: lowest common ancestor of 2 and 4: 2
  search tree: lowest common ancestor of 3 and 5: 4
tree [1, 2, 3, None, None, 4, 5] as text
  preorder with markers: '1,2,#,#,3,4,#,#,5,#,#'
  level order:           '1,2,3,#,#,4,5'
  read back, the same tree: True
  2 on the left / on the right, without markers: '1,2' / '1,2'; with markers: '1,2,#,#,#' / '1,#,2,#,#'
  values with ',' and '#' inside: '12:home, garden10:#1 sellers##4:toys##' -> same tree: True
  a search tree from preorder alone: [6, 2, None, 0, 4, None, None, 3, 5]
the made-up category tree: 97 categories
  nearest category holding small_appliances and housewares: kitchen
  nearest category holding small_appliances and furniture_decor: home
  nearest category holding small_appliances and auto: all
  nearest category holding kitchen and small_appliances: kitchen
  as one line: 1,621 characters, starting 'all:6,business:3,auto:0,security:2,security_'...
  read back, the same tree: True
```

The three numbers in brackets are the answers of your recursion, your climb into a set, and the ready two pointers: they must agree. The line about the stranger shows the trap of theory part 5. The last block is Priya's ticket: the nearest shared category, and the menu as one line that comes back with the same shape.

Now the measurements. [`measure_trees.py`](../../labs/153-drill-ancestors-and-trees-as-text/measure_trees.py) has its own finished functions, so it works before you fill your gaps. Every time is a **median** (the middle value after sorting) of 5 runs, because other programs share this server. It takes about 12 seconds:

```bash
uv run python labs/153-drill-ancestors-and-trees-as-text/measure_trees.py
```

Ours (the full output is in [`results.md`](../../labs/153-drill-ancestors-and-trees-as-text/results.md)):

```
1. A chain of 100,000 nodes (each node only a right child), recursion limit 1000
   recursive serialize:       RecursionError (maximum recursion depth exceeded...)
   recursive lca:             RecursionError (maximum recursion depth exceeded...)
   recursive nested dicts:    RecursionError (maximum recursion depth exceeded...)
   json.dumps of those dicts: RecursionError (maximum recursion depth exceeded while encoding ...)
   json.loads of that JSON:   RecursionError (maximum recursion depth exceeded while decoding ...)
   iterative serialize      21.46 ms  -> 788,891 characters, 100,001 markers
   iterative deserialize   111.10 ms  -> same tree: True
   lca with parent pointers (deepest node and node 50,000)     6.07 ms -> 50,000
2. A search tree of 100,000 values inserted in random order: height 37
   recursive serialize      28.26 ms
   iterative serialize      38.24 ms  (same text: True)
   iterative deserialize   141.55 ms  -> same tree: True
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

We ran it four times: the counts, sizes and errors were the same every time, and the times moved by up to about a third. Yours will differ. What to look at:

- **Part 1:** on a chain, everything recursive fails, the standard `json` module included; the stack and the parent pointers do not.
- **Parts 2 and 3:** on a bushy tree recursion is fine; the walk down a search tree is tens of thousands of times faster than a walk over the whole tree.
- **Part 4:** preorder and level order cost the same; markers cost about a fifth of the text here; nested JSON almost three times as much.
- **Part 7:** a decision tree in scikit-learn is a preorder with -1 as its null marker.

### What you built

- The lowest common ancestor three ways, `lca`, `lca_with_parents` and `lca_bst`, with the two-pointer and the missing-node versions beside them: [`gym/153-drill-ancestors-and-trees-as-text/task.py`](../../gym/153-drill-ancestors-and-trees-as-text/task.py)
- `serialize` and `deserialize`, preorder with a null marker, and the forms for deep trees, for level order and for values with the separator inside
- Tests against slow, clearly right answers and 2,000 random round trips: [`test_task.py`](../../gym/153-drill-ancestors-and-trees-as-text/test_task.py)
- The measurements on deep and bushy trees, text sizes, scikit-learn's stored tree and the category tree: [`labs/153-drill-ancestors-and-trees-as-text/measure_trees.py`](../../labs/153-drill-ancestors-and-trees-as-text/measure_trees.py)
- An answer for Priya: the nearest category holding a blender and a frying pan is `kitchen`, found by climbing the parent pointers; the menu goes out as one line of 1,621 characters, preorder with child counts, and comes back with every category in its place.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **lowest common ancestor** of two nodes is the deepest node above both (a node counts as its own ancestor); a **parent pointer** is an arrow from a node up to its parent; a **binary search tree** has smaller values on the left and bigger ones on the right of every node; **preorder** writes a node, then its left subtree, then its right subtree; a **null marker** (`#`) stands for a missing child.

**1.** On the tree `[3, 5, 1, 6, 2, 0, 8, None, None, 7, 4]`, what is the lowest common ancestor of the nodes 5 and 4?

- A. 5: 4 is below 5, and a node counts as its own ancestor
- B. 3, the root
- C. 2, the parent of 4
- D. There is none, because 5 is not below 4

**Your answer:**

**2.** Asked about node 6 and a node that holds the value 5 but is not in the tree, `lca()` answered `TreeNode(6)`. Why, and what does `lca_maybe_missing()` do differently?

- A. `lca()` compares values, and 5 is in the tree
- B. `lca()` always returns its first argument
- C. `lca()` stops at 6 without looking further and never learns that the other node is missing; `lca_maybe_missing()` visits every node, counts how many of the two it met, and answers None unless it met both
- D. Both give the same answer; the stranger is ignored

**Your answer:**

**3.** What do `lca_with_parents()` (climb into a set) and `lca_two_pointers()` cost, for a tree of height h?

- A. Both O(n) time, because they search the whole tree
- B. Both O(h) time; the set takes O(h) memory, the two pointers O(1)
- C. The set O(h) time, the two pointers O(h²), because they walk each path twice
- D. Both O(1), because a parent pointer is one step

**Your answer:**

**4.** `lca_bst(3, 5)` on the search tree `[6, 2, 8, 0, 4, 7, 9, None, None, 3, 5]`: which nodes does it visit, and what does it return?

- A. All nine nodes, then 4
- B. 6 only, and returns 6, because the root is above everything
- C. 6, 2, 4, 3 and 5, and returns 2
- D. 6 (both smaller: go left), 2 (both bigger: go right), 4 (between them): it returns 4

**Your answer:**

**5.** On the search tree of 100,000 random values, the walk down took 0.39 µs per question and the one-pass recursion 14.04 ms. What explains a factor of about 36,000?

- A. The recursion had a bug that made it repeat work
- B. The walk down used several threads
- C. The two gave different answers
- D. The walk down costs O(h), one step per level of a tree 37 levels deep; the recursion ignores the order of the values and may visit all 100,000 nodes, O(n)

**Your answer:**

**6.** Why does `preorder_without_markers()` give `1,2` both for `[1, 2]` and for `[1, None, 2]`, and what fixes it?

- A. Without markers nothing says whether 2 is a left or a right child; with markers the texts differ, `1,2,#,#,#` and `1,#,2,#,#`
- B. Because the values are the same; nothing can tell the two trees apart
- C. It is a bug of the function; preorder alone always keeps the shape
- D. Because preorder sorts the values

**Your answer:**

**7.** A binary tree has n nodes. How many `#` markers does `serialize()` write?

- A. n − 1
- B. n
- C. n + 1
- D. 2n

**Your answer:**

**8.** On a chain of 100,000 nodes, the recursive `serialize` and `json.dumps` of the same tree as nested objects both raised `RecursionError`. What is the usual fix?

- A. Write the values in a different order
- B. Use a list as a stack of your own (push the right child before the left one), which has no limit but memory: it wrote the chain in 21.46 ms; raising the recursion limit also worked here, but the documentation warns it can crash
- C. Split the tree into 100 trees of 1,000 nodes
- D. Nothing can serialize a tree that deep

**Your answer:**

**9.** A category is called `home, garden`, and the format joins values with commas. What goes wrong, and what is one fix?

- A. Nothing: the reader knows the names of all categories
- B. The comma is removed, and the name becomes `home garden`
- C. The value is cut into two tokens, and the tree comes back with the wrong shape; one fix is to write each value with its length in front, `12:home, garden`, so the reader takes exactly 12 characters
- D. Python raises an error when a value contains a comma

**Your answer:**

**10.** For the same search tree of 100,000 values, the lab measured 888,764 characters for preorder with markers, 888,736 for level order, 688,762 for preorder without markers and 2,588,767 for nested JSON. Which reading is right?

- A. Level order is much smaller, so it is always the better format
- B. Preorder and level order hold the same tokens in another order, so they are almost the same size; the shorter form without markers is enough only because this is a search tree; nested JSON repeats the field names in every node
- C. Preorder without markers is always enough, for any tree
- D. JSON is bigger because it stores the tree twice

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a coding round, also write the code: the model answers have it.

A few words appear in almost every question:

- **Binary tree:** every node has at most a left and a right child; the **root** is the top node, a **leaf** has no children; the **height** h is the longest path down.
- **Lowest common ancestor:** the deepest node that is an ancestor of both of two nodes (a node is its own ancestor).
- **Parent pointer:** an arrow from a node up to its parent.
- **Serialize:** turn a structure into text that can be saved or sent; **deserialize** turns it back.
- **Complexity:** how time and memory grow with the number of nodes n, in big O.

### Coding round (machine learning, data and AI engineering)

**1. Find the lowest common ancestor of two nodes in a binary tree.**

*Clarify: both in the tree? Nodes or values? Brute force with two paths, then the one-pass recursion and its three cases. O(n) time, O(h) memory.*

**2. Now every node has a pointer to its parent, and you do not get the root.**

*Climb into a set; then the two pointers that swap starts, like two linked lists that meet. O(h) time; O(h) or O(1) memory.*

**3. Find the lowest common ancestor in a binary search tree.**

*Use the order: both smaller, go left; both bigger, go right; else here. A loop. O(h).*

**4. What if one of the two nodes may not be in the tree?**

*Why the recursion answers wrong; visit everything and count, or check first.*

**5. Serialize and deserialize a binary tree.**

*Preorder with a null marker; a shared iterator to read back; n + 1 markers; checks for broken text.*

**6. Why is preorder alone not enough to rebuild a tree? What is?**

*Two shapes, one text. Markers; preorder plus inorder with all values different; a search tree's preorder alone.*

**7. Your tree is 100,000 levels deep. What breaks, and how do you fix it?**

*The recursion limit, and nested JSON too; an explicit stack; parent pointers; raising the limit and its risk.*

**8. The values are texts that may contain your separator. How do you serialize?**

*Escaping, quoting, a length in front; the nasty test values.*

**9. Serialize a tree in which a node can have any number of children.**

*No left and right to mark: write the number of children, or a closing marker.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| ML 15 | Find the lowest common ancestor of two nodes in a binary tree, also when every node has a parent pointer | [Interview questions 1 to 4](#answers-interview-questions), [Theory, parts 2 to 5](#2-the-lowest-common-ancestor-and-the-one-pass-recursion), [Practice, step 2](#2-three-ancestor-gaps-against-the-clock-4-min) |
| ML 17 | Serialize and deserialize a binary tree | [Interview questions 5 to 9](#answers-interview-questions), [Theory, parts 6 to 10](#6-a-tree-as-one-line-of-text-preorder-with-a-null-marker), [Practice, step 3](#3-two-text-gaps-3-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 153 | [Drill: ancestors and trees as text](phase-13-trees-and-boosting/153-drill-ancestors-and-trees-as-text.md) | Drill | 7/10 | 9/10 | 2027-08-14 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 153 · Drill: ancestors and trees as text | Lowest common ancestor in a search tree of 100,000 random values (height 37), time per question | walk down by the order: 0.39 µs | one-pass recursion over the tree: 14.04 ms | `uv run python labs/153-drill-ancestors-and-trees-as-text/measure_trees.py` |
| N+1 | 153 · Drill: ancestors and trees as text | Writing a chain of 100,000 nodes as preorder text | explicit stack: 21.46 ms, 788,891 characters | recursion and `json.dumps`: RecursionError at the default limit of 1,000 | `uv run python labs/153-drill-ancestors-and-trees-as-text/measure_trees.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 153: drill, ancestors and trees as text"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Drill: did you mean? Edit distance', theory part 4: "every call waits for the calls it made, and the waiting calls pile up on the call stack", and Python stops at 1,000 of them by default (`sys.getrecursionlimit()`). The deepest chain of waiting calls was about as long as the two words together, so 450 + 450 fit and 500 + 500 did not. This page meets the same limit on a tree 100,000 levels deep.
*Why not the others:* B: the memo held 160,801 answers for 400 letters without trouble; the error was about depth, not memory. C: there is no such limit on arguments. D: any letters work; the length decided.

**2. C.** Taught in 'How fast is your code?', the rules for counting work: "A function that calls itself twice on half the input and does O(n) work besides (merge sort ...) is O(n log n)." Halving gives about log₂ n levels, and each level does O(n) work in all. The tree recursions of this page visit each node once: O(n).
*Why not the others:* A: the merging alone is O(n) per level, and there are about log n levels. B: that is a function that calls itself twice on n − 1, not on half. D: that is two loops one inside another.

**3. B.** Taught in 'CTEs, subqueries and views', theory part 4: "Walking up works the same way, with the step 'the parent of the row found last time': from `small_appliances` it finds `appliances`, `kitchen`, `home`, `all`, and stops at the root, which has no parent." That walk up is the climb from p of this page's `lca_with_parents()`, written in SQL.
*Why not the others:* A: each round reads only the parents of the last round's rows. C: the step repeats until a round finds nothing new. D: it ends at the root; only a loop in bad data makes it endless.

**4. D.** Taught in 'Many-to-many and hierarchies', theory part 6: one row for every pair (ancestor, descendant), with the number of steps between them, "the pair of each item with itself included"; `small_appliances` has (all, 4), (home, 3), (kitchen, 2), (appliances, 1) and (small_appliances, 0). The rows of one item are its ancestor set, the set this page's climb builds.
*Why not the others:* A: that is the parent-child table. B: that would be a list column, not a closure table. C: sharing a parent is not what it stores.

**5. D.** Taught in 'Drill: an LRU cache', theory, the linked-list questions: "O(n) time, O(1) memory, instead of a set of every node seen (O(n) memory)." This page's `lca_two_pointers()` makes the same trade against `lca_with_parents()`: two pointers instead of a set.
*Why not the others:* A: it finds whether there is a cycle, not the length (that needs more steps). B: it starts at the head. C: both are O(n) time.

**6. C.** Taught in 'Drill: count things with Python': "a key must be hashable, that is, it must never change (text, numbers and tuples ... can be keys; a list cannot, because changing it would change its hash and lose it". This page puts tree nodes into a set; by default an object is hashed by its identity, so it works.
*Why not the others:* A: speed is not the reason. B: lists hold anything. D: keys can be any hashable value.

**7. B.** Taught in 'Drill: intervals and stacks in Python', theory part 6: `append(x)` pushes and `pop()` takes the last item, "both amortized O(1)"; "Do not use `pop(0)`: it moves every other item, O(n)." This page's explicit stack writes a chain of 100,000 nodes with those two operations.
*Why not the others:* A: the end of a list is cheap. C: finding the first item is fast, but closing the hole it leaves is not. D: `pop()` without a position takes the last item.

**8. C.** Taught in 'Drill: binary search without mistakes', theory part 1: rounds = ⌈log₂(n + 1)⌉, read "the logarithm to base 2 of n plus 1, rounded up"; log₂(7,688,948) = 22.87, so 23 rounds. A binary search tree is binary search built into the shape: a bushy one is found in a few dozen steps (height 37 for 100,000 random values on this page).
*Why not the others:* A and B: too few; 2¹² = 4,096 places cannot hold 7.7 million rides. D: that is half of the rides, a walk through half the list.

**9. D.** Taught in 'Generators, decorators and context managers', theory: `next(it)` gives the next value, "or raises `StopIteration` when there is none", and `next(gen, "empty")` gives the default instead. This page's `deserialize()` shares one iterator among all its calls; a text that ends too early makes `next()` raise `StopIteration`.
*Why not the others:* A: an iterator is used once; it does not start again. B: only `next(it, None)` returns None. C: a used value is gone.

**10. A.** Taught in 'Python traps that interviewers love': a default value is computed once, when the function is defined, and every call that does not pass the argument shares it; the fix is `out=None` and `out = [] if out is None else out` inside. A recursive tree helper with `out=[]` is a classic way to meet this trap; this page's `serialize()` makes a new `tokens` list on every call instead.
*Why not the others:* B: that would need a new list per call. C: `append` adds at the end, so 9 comes last. D: a list is allowed as a default; that is why the trap exists.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** A node counts as its own ancestor, so 5 is an ancestor of 5 and of 4 (which is below 5, through 2); nothing deeper is above both. The recursion finds it at once: the call at 5 returns 5, the right side of 3 returns None, and 3 passes 5 up (theory part 2).
*Why not the others:* B: 3 is a common ancestor, but not the lowest. C: 2 is not an ancestor of 5. D: the lowest common ancestor may be one of the two nodes.

**2. C.** The recursion returns a node as soon as it meets p or q, and is right only if both are surely in the tree: then a missing second node "below or elsewhere" is always found. With a stranger, the left side brings 6, nothing else is found, and 6 is passed up (theory part 5). `lca_maybe_missing()` walks every node, children first, counts the two nodes it met, and answers only with both.
*Why not the others:* A: it compares nodes with `is`; the stranger only holds the value 5. B: it returns whichever node it found, or the split point. D: they differ: `TreeNode(6)` against None.

**3. B.** Both only climb from the two nodes to the root: at most h + 1 steps each, O(h) time. The set holds the nodes of one climb, O(h) memory; the two pointers hold two nodes, O(1). Each pointer walks both paths once, which is still O(h) (theory part 3).
*Why not the others:* A: with parent pointers no search is needed. C: walking two paths one after another adds, it does not multiply. D: the climb takes one step per level, not one step in all.

**4. D.** At 6, both 3 and 5 are smaller: go left. At 2, both are bigger: go right. At 4, 3 is smaller and 5 bigger: the split point, so 4 is returned. Three nodes visited, one per level (theory part 4).
*Why not the others:* A: the walk never visits the other side. B: the root is a common ancestor, not the lowest one. C: 3 and 5 are both bigger than 2, so 2 cannot be the split point.

**5. D.** O(h) with h = 37 against O(n) with n = 100,000: the walk down uses the order to throw away one side at each step, while the recursion of theory part 2 works on any tree and may visit every node (theory part 4, lab part 3). 14.04 ms ÷ 0.39 µs ≈ 36,000.
*Why not the others:* A: it visits each node at most once; it is O(n) by design. B: everything ran in one thread. C: the lab checked that all three agree.

**6. A.** The values alone say nothing about the sides. The markers do: `1,2,#,#,#` says 2 is the left child (its two missing children come before the missing right child of 1), and `1,#,2,#,#` says the left child is missing (theory part 7).
*Why not the others:* B: the markers tell them apart. C: the function is right; the form without markers loses the shape for every tree that is not a search tree. D: preorder writes the values in visiting order, it does not sort.

**7. C.** Every node has two places for children, 2n in all, and every node but the root fills one: n − 1. So 2n − (n − 1) = n + 1 places are empty, each with a `#`. The tree of 100,000 nodes had 100,001 markers, and the empty tree has one (theory part 6).
*Why not the others:* A and B: too few; even one leaf has two missing children. D: that would count filled places as empty too.

**8. B.** The explicit stack keeps its waiting nodes in a list, which grows in memory and has no limit of 1,000; it wrote the chain in 21.46 ms, and the iterative reader read it back in 111.10 ms (theory part 10, lab part 1). A raised limit worked in a second process on Python 3.12, but the documentation warns that "a too-high limit can lead to a crash".
*Why not the others:* A: any order written by recursion is as deep as the tree. C: that changes the data, not the method. D: the stack did it.

**9. C.** The reader splits on every comma, so `home, garden` becomes two values, and every later token lands in the wrong place. A length in front (`12:home, garden`) lets the reader take exactly 12 characters, whatever they are; escaping (`home\, garden`) and quoting are the other standard fixes (theory part 9).
*Why not the others:* A: the reader only sees tokens. B: nothing removes the comma; it splits there. D: Python splits without complaint, and that is the danger.

**10. B.** Level order and preorder both hold n values and the markers (level order cuts the trailing ones: 28 characters here). Without markers the text is shorter by the 100,001 markers and their commas, and it is enough only for a search tree, whose order fixes the shape. Nested JSON writes the field names and braces in every node (theory parts 7 and 8, lab part 4).
*Why not the others:* A: 888,736 against 888,764 is not much smaller. C: `[1, 2]` and `[1, None, 2]` show it is not, outside search trees. D: it stores the tree once, with more characters per node.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Find the lowest common ancestor of two nodes in a binary tree.

- **Clarify:** are p and q nodes (compare with `is`) or values (can they repeat)? Are both surely in the tree? Is it a **binary search tree** (then question 3)? Are there **parent pointers** (then question 2)? A node counts as its own ancestor.
- **Brute force:** find the path from the root to p and to q, and keep the last node they share: O(n) time, O(h) memory for the paths.
- **Plan:** one **postorder** walk (children before the node). Each call returns what it found below: None, p or q, or the answer.

```python
def lca(root, p, q):
    if root is None or root is p or root is q:
        return root
    left = lca(root.left, p, q)
    right = lca(root.right, p, q)
    if left is not None and right is not None:
        return root  # one on each side: the split point
    return left if left is not None else right
```

- **Test out loud:** on `[3, 5, 1, 6, 2, 0, 8, None, None, 7, 4]`: (5, 1) → 3; (5, 4) → 5 (own ancestor); (6, 4) → 5; p = q → p.
- **Complexity:** O(n) time, each node at most once; O(h) memory for the call stack, from O(log n) when bushy to O(n) for a chain (then write it with an explicit stack, question 7).
- **Why it is right:** if p and q are in different subtrees of a node, that node is the deepest one above both; if one is below the other, the upper one is found first and returned, and the other side brings nothing.

#### 2. Now every node has a pointer to its parent, and you do not get the root.

- **Plan A, a set:** climb from p to the root, adding every node to a set; climb from q until a node is in the set. O(h) time, O(h) memory.

```python
def lca_with_parents(p, q):
    seen = set()
    while p is not None:
        seen.add(p)
        p = p.parent
    while q is not None:
        if q in seen:
            return q
        q = q.parent
    return None
```

- **Plan B, O(1) memory:** the two ways up are two **linked lists** that merge at the answer, so this is **intersection of two linked lists**. Two pointers; each restarts at the other node when it falls off the root. Both walk the two paths in all, the same number of steps, so they meet at the merge point (or both at None if there is none).

```python
def lca_two_pointers(p, q):
    a, b = p, q
    while a is not b:
        a = a.parent if a is not None else q
        b = b.parent if b is not None else p
    return a
```

- **Plan C:** compute both depths by climbing, lift the deeper node by the difference, then climb both together until they are the same node. O(h), O(1).
- **Trace for B,** p = 6, q = 4: a goes 6, 5, 3, None, 4, 2, 5; b goes 4, 2, 5, 3, None, 6, 5: they meet at 5.
- **Where it shows up:** categories with a parent column (the nearest category holding two products: `kitchen` for a blender and a frying pan in Orbit's made-up tree), organization charts (the nearest manager over two employees), version histories (the merge base of two branches in git is a common ancestor in the history of commits).

#### 3. Find the lowest common ancestor in a binary search tree.

- **Plan:** use the order. Both values smaller than the node: go left; both bigger: go right; otherwise the node is between them or equal to one of them, so it is the answer. Write it as a loop.

```python
def lca_bst(root, p, q):
    small, big = sorted((p.val, q.val))
    node = root
    while node is not None:
        if big < node.val:
            node = node.left
        elif small > node.val:
            node = node.right
        else:
            return node
    return None
```

- **Test:** on `[6, 2, 8, 0, 4, 7, 9, None, None, 3, 5]`: (2, 8) → 6, (2, 4) → 2, (3, 5) → 4.
- **Complexity:** O(h) time, O(1) memory. h is about log n only if the tree is balanced: 37 levels for 100,000 random values, 99,999 for sorted insertions. Measured: 0.39 µs per question against 14.04 ms for the general recursion on the same tree.
- **Follow-ups:** repeated values (agree whether equal values go left or right); a self-balancing tree (red-black, AVL) keeps h at O(log n); many questions on one fixed tree have faster methods (binary lifting, which stores the ancestors 1, 2, 4, 8, ... steps up; O(log n) per question after O(n log n) preparation).

#### 4. What if one of the two nodes may not be in the tree?

- **Why the plain recursion fails:** it returns p as soon as it meets it, without looking below, so if q is missing it still answers p. Our run: asked about node 6 and a node not in the tree, it answered 6.
- **Fix 1:** visit every node (no early stop), count how many of p and q you met, and return the answer only if you met both (one, if p is q). Still O(n) time, O(h) memory.

```python
def lca_maybe_missing(root, p, q):
    found = 0

    def walk(node):
        nonlocal found
        if node is None:
            return None
        left, right = walk(node.left), walk(node.right)  # children first: no early stop
        if node is p or node is q:
            found += 1
            return node
        if left is not None and right is not None:
            return node
        return left if left is not None else right

    answer = walk(root)
    return answer if found == (1 if p is q else 2) else None
```

- **Fix 2:** first check that both are in the tree (two searches, O(n)), then run the normal recursion.
- **With parent pointers and no root:** climb each node to its root and check that it is your tree's root.

#### 5. Serialize and deserialize a binary tree.

- **Clarify:** what values (whole numbers? texts that may contain the separator, question 8)? Must the text be readable by people, or only compact? How deep can the tree be (question 7)?
- **Plan:** **preorder** with a **null marker** `#` for every missing child, commas between: `[1, 2, 3, None, None, 4, 5]` → `1,2,#,#,3,4,#,#,5,#,#`. Read back with **one shared iterator**: a token is either `#` (no node) or a node followed by its whole left subtree and then its whole right subtree.

```python
def serialize(root):
    tokens = []

    def walk(node):
        if node is None:
            tokens.append("#")
            return
        tokens.append(str(node.val))
        walk(node.left)
        walk(node.right)

    walk(root)
    return ",".join(tokens)


def deserialize(text):
    tokens = iter(text.split(","))

    def build_next():
        token = next(tokens)
        if token == "#":
            return None
        node = TreeNode(int(token))
        node.left = build_next()
        node.right = build_next()
        return node

    return build_next()
```

- **Facts to say:** a tree of n nodes has exactly n + 1 markers (2n child places, n − 1 filled); the empty tree is `#`.
- **Complexity:** O(n) time both ways, O(n) memory for the text, O(h) for the recursion.
- **Test:** the round trip on the empty tree, one node, a left-only and a right-only chain, negative values; and broken input (`1,#` too short, `1,#,#,#` too long) must raise an error.
- **Alternatives:** level order with a queue, LeetCode's own format (`1,2,3,#,#,4,5`), almost the same size (888,736 against 888,764 characters for 100,000 values); JSON, readable but almost three times bigger and nested as deep as the tree.

#### 6. Why is preorder alone not enough to rebuild a tree? What is?

- **Why not:** without markers, `[1, 2]` and `[1, None, 2]` both give `1,2`: nothing says on which side 2 hangs.
- **Enough:** (a) preorder **with null markers**, any tree; (b) preorder **plus inorder**, if all values are different: the first preorder value is the root, and its position in the inorder splits the left and the right subtree (with a dictionary from value to position, O(n)); (c) for a **binary search tree**, preorder alone, because the order fixes the shape (O(n) with a stack, or with lower and upper bounds).
- **Not enough:** inorder alone (every search tree of the same values has the same inorder); preorder plus postorder, unless every node has 0 or 2 children; any two orders when values repeat (`[1, 1]` against `[1, None, 1]`).

#### 7. Your tree is 100,000 levels deep. What breaks, and how do you fix it?

- **What breaks:** every recursive walk, at Python's default limit of 1,000 waiting calls. Measured on a chain of 100,000 nodes: recursive serialize, recursive LCA, and even `json.dumps` and `json.loads` of the tree as nested objects all raised `RecursionError`.
- **Fix:** an **explicit stack** (a Python list): for preorder, pop a node, write it, push the right child and then the left. It wrote the chain in 21.46 ms; a reader with a stack of waiting nodes read it back in 111.10 ms. For LCA with parent pointers, the climbs are loops already (6.07 ms on the chain).
- **Raising the limit:** `sys.setrecursionlimit(250_000)` worked in our run on Python 3.12, but the documentation warns that "a too-high limit can lead to a crash"; say it, and prefer the stack when the depth has no bound.
- **Also:** do not store such trees as nested JSON; a flat form (preorder text, or arrays of children like scikit-learn's) has no depth problem.

#### 8. The values are texts that may contain your separator. How do you serialize?

- **The problem:** `home, garden` is split into two tokens, and the tree comes back with the wrong shape.
- **Options:** **escaping** (a backslash before the separator, the marker and the backslash itself); **quoting** (quotes around values, a doubled quote inside, as in CSV); a **length prefix** (`12:home, garden`: read the digits up to the colon, then exactly that many characters; no separator needed, and a value token always starts with a digit, so `#` stays a safe marker); or a standard format (JSON, or a binary format such as Protocol Buffers) that already solves it.
- **Test values:** the empty text, a value that is only the separator, a value equal to the marker, a value that looks like a length prefix (`12:3,#`).
- **Example:** `serialize_text()` wrote "home, garden" with children "#1 sellers" and "toys" as `12:home, garden10:#1 sellers##4:toys##`, and read it back unchanged.

#### 9. Serialize a tree in which a node can have any number of children.

- **The problem:** there is no left and right, so "missing child" markers do not apply.
- **Option 1, child counts:** preorder, each node with the number of its children: `all:6,business:3,auto:0,...`. The reader keeps a stack of [node, children still to read]: a node whose count reaches 0 leaves the stack, and the node on top is the parent of the next token. Orbit's made-up category tree of 97 categories took 1,621 characters this way and came back with every parent right.
- **Option 2, an end marker:** after the children of a node, write a marker that closes its list (like a closing bracket): `all,home,furniture,...,),),)`.
- **Option 3, a parent column:** a row per node with its parent, as the table `category_tree` stores it; the reader builds a dictionary from parent to children. Simple and flat, but the reader must check that it really is one tree (one root, no loops).
- **Sort the children** before writing, so that the same tree always gives the same text and two versions can be compared line by line.

### Answers: practice

Gap 1, `lca` (in place of the hint and `return None`):

```python
    if root is None or root is p or root is q:
        return root  # an empty subtree, or one of the two nodes itself
    left = lca(root.left, p, q)  # what the left subtree holds
    right = lca(root.right, p, q)  # what the right subtree holds
    if left is not None and right is not None:
        return root  # p on one side, q on the other: this node is the split point
    return left if left is not None else right  # pass up what was found (or None)
```

Gap 2, `lca_with_parents` (in place of the hint and `return None`):

```python
    seen = set()
    while p is not None:  # climb from p to the root, remembering every node
        seen.add(p)
        p = p.parent
    while q is not None:  # climb from q: the first remembered node is the answer
        if q in seen:
            return q
        q = q.parent
    return None  # two different trees
```

Gap 3, `lca_bst` (in place of the hint and `return None`):

```python
    small, big = sorted((p.val, q.val))
    node = root
    while node is not None:
        if big < node.val:  # both smaller: the answer is on the left
            node = node.left
        elif small > node.val:  # both bigger: the answer is on the right
            node = node.right
        else:  # the node lies between them (or is one of them): the split point
            return node
    return None
```

Gap 4, the body of `walk(node)` inside `serialize` (after its docstring):

```python
        if node is None:
            tokens.append(NULL)  # mark the missing child
            return
        tokens.append(str(node.val))  # the node first (preorder)...
        walk(node.left)  # ...then its whole left subtree...
        walk(node.right)  # ...then its whole right subtree
```

Gap 5, the body of `build_next(tokens)` inside `deserialize` (after its docstring):

```python
        token = next(tokens)
        if token == NULL:
            return None  # no node here
        node = TreeNode(int(token))
        node.left = build_next(tokens)  # the tokens right after a node: its left subtree...
        node.right = build_next(tokens)  # ...and then its right subtree
        return node
```

With these lines, `uv run pytest gym/153-drill-ancestors-and-trees-as-text` says `30 passed`.

Notes:

- In gap 1, `return left or right` works too here, because a `TreeNode` has no length and so always counts as true; `is not None` says what you mean and stays right for objects that can be false.
- In gap 2, `while q not in seen: q = q.parent` is shorter, but it fails with an `AttributeError` (None has no `parent`) when the two nodes are in different trees; the test with two trees catches it.
- In gap 3, a recursion (`return lca_bst(root.left, p, q)`) is right on small trees and raises `RecursionError` on the test's search tree of 5,000 levels. `sorted((p.val, q.val))` makes the order of p and q irrelevant; comparing each value separately (`p.val < node.val and q.val < node.val`) is the same.
- In gap 4, writing `walk(node.right)` before `walk(node.left)` still gives a text that a matching reader could read, but not preorder: the test compares with `serialize_iterative()`.
- In gap 5, `int(token)` matters: without it the values come back as texts, and the round-trip test sees `"1"` where it expects `1`. Building a list of tokens and passing a position number is fine if every call shares the same position (a `nonlocal` variable); passing `tokens[1:]` to each call copies the list every time, O(n²), and loses track of what the left subtree used.

---

<!-- nav:start -->
**Previous:** [152 · Stacking and blending](152-stacking-and-blending.md) · **Next:** [154 · Review: trees and boosting](154-review-trees-and-boosting.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 10 iterations)
<!-- nav:end -->
