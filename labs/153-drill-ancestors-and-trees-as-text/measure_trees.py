"""Ancestors and trees as text: how deep trees break recursion, and how big each text form is.

Run (from the project folder, ~/orbit):

    uv run python labs/153-drill-ancestors-and-trees-as-text/measure_trees.py

It takes about a minute, needs no graphics card and no database, and changes nothing. It does
not use your task.py from gym/: it has its own finished functions, so it works before you fill
your gaps. Part 6 starts a second Python process for a few seconds.

What the script does:
    1. Builds a chain of 100,000 nodes (each node has only a right child: the worst shape a
       tree can have, 100,000 levels deep) and tries the recursive functions on it: writing it
       as text, finding a lowest common ancestor, and Python's json module on the same tree as
       nested objects. Then the versions with a stack of our own and with parent pointers, timed.
    2. Builds a binary search tree of 100,000 different values inserted in a random order (a
       bushy tree, about 40 levels deep) and times the same functions; there recursion works.
    3. Times the lowest common ancestor three ways on that tree: walking down by the order of
       the values, climbing with parent pointers, and the one-pass recursion over the whole tree.
    4. Measures the size of each text form of the same tree: preorder with null markers, level
       order, preorder without markers (enough for a search tree only), and nested JSON.
    5. The "array" form (the children of position i at 2i + 1 and 2i + 2), on a chain: how many
       places it needs.
    6. Raises Python's recursion limit in a separate process and runs the recursive writer on
       the chain of part 1 again.
    7. Opens a decision tree of scikit-learn: are its nodes numbered in preorder, and what marks
       a missing child?
    8. The made-up category tree of 'CTEs, subqueries and views' (read from its SQL file): for
       every pair of the 71 real categories, at which level is their nearest common category?

Words used below:
    node, root      one box of the tree; the root is the top box
    chain           a tree in which every node has one child: it looks like a linked list
    height          the number of steps on the longest path from the root down to a leaf
    preorder        a node first, then its whole left subtree, then its whole right subtree
    null marker     the token "#" written where a child is missing
    recursion       a function that calls itself; Python allows 1,000 waiting calls by default,
                    and one more raises RecursionError
    median          the middle value after sorting: of 3, 9 and 4 ms it is 4 ms, so one slow run
                    caused by another program on the server does not move it
    µs, ms          a microsecond (a millionth of a second), a millisecond (a thousandth)
"""

import json
import random
import re
import statistics
import subprocess
import sys
import time
from collections import Counter, deque
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
NULL, SEP = "#", ","

# --- The finished functions (the same as the solutions of the drill) -------------------------------


class Node:
    """A tree node with a value, two children and a parent pointer."""

    __slots__ = ("left", "parent", "right", "val")

    def __init__(self, val):
        self.val, self.left, self.right, self.parent = val, None, None, None


def serialize_recursive(root):
    """Preorder with "#" markers, by recursion: one waiting call per level."""
    tokens = []

    def walk(node):
        if node is None:
            tokens.append(NULL)
            return
        tokens.append(str(node.val))
        walk(node.left)
        walk(node.right)

    walk(root)
    return SEP.join(tokens)


def serialize_iterative(root):
    """The same text with a list used as a stack: no recursion, so no depth limit."""
    tokens, stack = [], [root]
    while stack:
        node = stack.pop()
        if node is None:
            tokens.append(NULL)
            continue
        tokens.append(str(node.val))
        stack.append(node.right)  # right first, so that the left comes off first
        stack.append(node.left)
    return SEP.join(tokens)


def deserialize_iterative(text):
    """The opposite of serialize_iterative(), with a stack of the nodes waiting for a child."""
    tokens = text.split(SEP)
    if tokens == [NULL]:
        return None
    root = Node(int(tokens[0]))
    stack = [[root, 0]]  # [node, 0 if its left child comes next, 1 if its right child]
    for token in tokens[1:]:
        parent, side = stack[-1]
        node = None if token == NULL else Node(int(token))
        if side == 0:
            parent.left = node
            stack[-1][1] = 1
        else:
            parent.right = node
            stack.pop()
        if node is not None:
            node.parent = parent
            stack.append([node, 0])
    return root


def same_tree(a, b):
    """True if the two trees have the same shape and values (a loop, no recursion)."""
    stack = [(a, b)]
    while stack:
        x, y = stack.pop()
        if x is None or y is None:
            if x is not y:
                return False
            continue
        if x.val != y.val:
            return False
        stack += [(x.left, y.left), (x.right, y.right)]
    return True


def lca_recursive(root, p, q):
    """The one-pass recursion: visits up to every node of the tree."""
    if root is None or root is p or root is q:
        return root
    left = lca_recursive(root.left, p, q)
    right = lca_recursive(root.right, p, q)
    if left is not None and right is not None:
        return root
    return left if left is not None else right


def lca_with_parents(p, q):
    """Climb from p into a set, then climb from q until a node in the set."""
    seen = set()
    while p is not None:
        seen.add(p)
        p = p.parent
    while q not in seen:
        q = q.parent
    return q


def lca_bst(root, p, q):
    """Walk down a search tree: left if both are smaller, right if both are bigger."""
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


def level_order_text(root):
    """LeetCode's level order: values level by level, "#" for a missing child, trailing "#" cut."""
    out, waiting = [], deque([root])
    while waiting:
        node = waiting.popleft()
        if node is None:
            out.append(NULL)
            continue
        out.append(str(node.val))
        waiting += [node.left, node.right]
    while out and out[-1] == NULL:
        out.pop()
    return SEP.join(out)


def as_nested(node):
    """The tree as nested dicts for json: {"v": 5, "l": {...}, "r": null}. Recursive."""
    if node is None:
        return None
    return {"v": node.val, "l": as_nested(node.left), "r": as_nested(node.right)}


# --- Helpers ----------------------------------------------------------------------------------------


def chain(n):
    """n nodes with values 0..n-1, each the right child of the one before; parents set."""
    root = node = Node(0)
    for value in range(1, n):
        child = Node(value)
        node.right, child.parent = child, node
        node = child
    return root, node  # the root and the deepest node


def random_bst(n, seed):
    """A search tree of n different values inserted in a random order; parents set."""
    rng = random.Random(seed)
    values = rng.sample(range(10 * n), n)
    root, nodes = None, []
    for value in values:
        node = Node(value)
        nodes.append(node)
        if root is None:
            root = node
            continue
        current = root
        while True:
            if value < current.val:
                if current.left is None:
                    current.left, node.parent = node, current
                    break
                current = current.left
            else:
                if current.right is None:
                    current.right, node.parent = node, current
                    break
                current = current.right
    return root, nodes


def height(root):
    """Steps on the longest path from the root down (a loop with a stack)."""
    best, stack = 0, [(root, 0)]
    while stack:
        node, depth = stack.pop()
        if node is None:
            continue
        best = max(best, depth)
        stack += [(node.left, depth + 1), (node.right, depth + 1)]
    return best


def median_time(fn, runs=5):
    """Run fn() `runs` times; return (median seconds, the last result)."""
    times, result = [], None
    for _ in range(runs):
        start = time.perf_counter()
        result = fn()
        times.append(time.perf_counter() - start)
    return statistics.median(times), result


def fmt(seconds):
    """1.234e-3 -> '1.23 ms', 4.5e-6 -> '4.50 µs'."""
    if seconds >= 1e-3:
        return f"{seconds * 1e3:8.2f} ms"
    return f"{seconds * 1e6:8.2f} µs"


def try_it(fn):
    """Run fn(); return 'ok' or the name of the error it raised."""
    try:
        fn()
        return "ok"
    except RecursionError as error:
        return f"RecursionError ({str(error)[:48]}...)"


# --- The parts ----------------------------------------------------------------------------------


def part1_chain(n=100_000):
    print(
        f"1. A chain of {n:,} nodes (each node only a right child), recursion limit {sys.getrecursionlimit()}"
    )
    root, bottom = chain(n)
    middle = root
    for _ in range(n // 2):
        middle = middle.right
    print(f"   recursive serialize:       {try_it(lambda: serialize_recursive(root))}")
    print(f"   recursive lca:             {try_it(lambda: lca_recursive(root, middle, bottom))}")
    print(f"   recursive nested dicts:    {try_it(lambda: as_nested(root))}")
    nested = None  # the same nested dicts, built bottom-up with a loop (no recursion)
    for value in range(n - 1, -1, -1):
        nested = {"v": value, "l": None, "r": nested}
    print(f"   json.dumps of those dicts: {try_it(lambda: json.dumps(nested))}")
    deep_json = '{"v": 0, "l": null, "r": ' * n + "null" + "}" * n  # the same tree as JSON text
    print(f"   json.loads of that JSON:   {try_it(lambda: json.loads(deep_json))}")
    t_ser, text = median_time(lambda: serialize_iterative(root))
    t_de, back = median_time(lambda: deserialize_iterative(text))
    print(
        f"   iterative serialize   {fmt(t_ser)}  -> {len(text):,} characters, {text.count(NULL):,} markers"
    )
    print(f"   iterative deserialize {fmt(t_de)}  -> same tree: {same_tree(root, back)}")
    t_par, answer = median_time(lambda: lca_with_parents(bottom, middle))
    print(
        f"   lca with parent pointers (deepest node and node {n // 2:,}) {fmt(t_par)} -> {answer.val:,}"
    )
    print("   (medians of 5 runs)")
    return text


def part2_and_3_bst(n=100_000):
    root, nodes = random_bst(n, seed=153)
    print(f"2. A search tree of {n:,} values inserted in random order: height {height(root)}")
    t_rec, text_rec = median_time(lambda: serialize_recursive(root))
    t_it, text_it = median_time(lambda: serialize_iterative(root))
    t_de, back = median_time(lambda: deserialize_iterative(text_it))
    print(f"   recursive serialize   {fmt(t_rec)}")
    print(f"   iterative serialize   {fmt(t_it)}  (same text: {text_rec == text_it})")
    print(f"   iterative deserialize {fmt(t_de)}  -> same tree: {same_tree(root, back)}")
    print("   (medians of 5 runs)")

    rng = random.Random(1530)
    pairs = [(rng.choice(nodes), rng.choice(nodes)) for _ in range(10_000)]
    print("3. Lowest common ancestor on that tree, time per question (median of 5 runs)")
    t_bst, a1 = median_time(lambda: [lca_bst(root, p, q) for p, q in pairs])
    t_par, a2 = median_time(lambda: [lca_with_parents(p, q) for p, q in pairs])
    few = pairs[:100]
    t_rec, a3 = median_time(lambda: [lca_recursive(root, p, q) for p, q in few])
    agree = all(x is y for x, y in zip(a1, a2, strict=True)) and all(
        x is y for x, y in zip(a1[:100], a3, strict=True)
    )
    print(
        f"   walk down by order (O(h))      {fmt(t_bst / len(pairs))}   ({len(pairs):,} questions)"
    )
    print(
        f"   parent pointers and a set (O(h)) {fmt(t_par / len(pairs))}   ({len(pairs):,} questions)"
    )
    print(f"   one-pass recursion (O(n))      {fmt(t_rec / len(few))}   ({len(few)} questions)")
    print(f"   the three agree: {agree}")
    return root, text_it


def part4_sizes(root, text):
    print("4. The same search tree of 100,000 values as text (characters)")
    level = level_order_text(root)
    bare = SEP.join(t for t in text.split(SEP) if t != NULL)
    nested = json.dumps(as_nested(root), separators=(",", ":"))
    for name, form in [
        ("preorder with markers", text),
        ("level order (LeetCode)", level),
        ("preorder without markers", bare),
        ("nested JSON, no spaces", nested),
    ]:
        print(f"   {name:26} {len(form):>10,}")
    print(f"   markers in the preorder: {text.count(NULL):,} (nodes + 1)")


def part5_array_form(n=30):
    print(f"5. The array form (children of place i at 2i + 1 and 2i + 2) of a chain of {n} nodes")
    last_place = 0
    for _ in range(n - 1):
        last_place = 2 * last_place + 2  # always the right child
    print(
        f"   the deepest node sits at place {last_place:,}: {last_place + 1:,} places for {n} nodes"
    )


def part6_raised_limit(text):
    print(
        "6. A second process with sys.setrecursionlimit(250_000), recursive serialize on the chain"
    )
    code = (
        "import sys, time\n"
        "sys.setrecursionlimit(250_000)\n"
        "class Node:\n"
        "    __slots__ = ('val', 'left', 'right')\n"
        "    def __init__(s, v): s.val, s.left, s.right = v, None, None\n"
        "root = node = Node(0)\n"
        "for v in range(1, 100_000):\n"
        "    node.right = Node(v); node = node.right\n"
        "tokens = []\n"
        "def walk(n):\n"
        "    if n is None:\n"
        "        tokens.append('#'); return\n"
        "    tokens.append(str(n.val)); walk(n.left); walk(n.right)\n"
        "start = time.perf_counter(); walk(root)\n"
        "print(f'{(time.perf_counter() - start) * 1e3:.2f} ms', len(','.join(tokens)))\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], check=False, capture_output=True, text=True, timeout=120
    )
    if done.returncode == 0:
        ms, chars = done.stdout.split(" ms ")
        same = int(chars) == len(text)
        print(
            f"   it worked: {ms} ms (one run), {int(chars):,} characters (same length as part 1: {same})"
        )
    else:
        print(f"   it failed: return code {done.returncode}, {done.stderr.strip()[-120:]}")


def part7_sklearn():
    import numpy as np
    from sklearn.tree import DecisionTreeClassifier

    print("7. scikit-learn's DecisionTreeClassifier: how the fitted tree is stored")
    rng = np.random.default_rng(0)
    features = rng.normal(size=(2_000, 3))
    labels = (features[:, 0] + features[:, 1] ** 2 > 0.5).astype(int)
    for setting in [{"max_depth": 6}, {"max_leaf_nodes": 30}]:
        tree = DecisionTreeClassifier(random_state=0, **setting).fit(features, labels).tree_
        left, right = tree.children_left, tree.children_right
        order, stack = [], [0]
        while stack:  # walk the stored tree in preorder, from node 0
            node = stack.pop()
            order.append(int(node))
            if left[node] != -1:
                stack += [right[node], left[node]]
        leaves = int((left == -1).sum())
        print(
            f"   {setting}: {tree.node_count} nodes, {leaves} leaves with children -1; "
            f"numbered in preorder: {order == list(range(tree.node_count))}"
        )


def part8_categories():
    path = PROJECT / "sql" / "017-ctes-subqueries-and-views" / "category_tree.sql"
    pair = re.compile(r"^\s*\('([a-z0-9_]+)', (?:NULL|'([a-z0-9_]+)')\)[,;]")
    parents = {}
    for line in path.read_text().splitlines():
        match = pair.match(line)
        if match:
            parents[match.group(1)] = match.group(2)
    has_child = {p for p in parents.values() if p is not None}
    leaves = sorted(c for c in parents if c not in has_child)

    def depth(name):
        steps = 0
        while parents[name] is not None:
            name, steps = parents[name], steps + 1
        return steps

    def nearest(a, b):
        seen = set()
        while a is not None:
            seen.add(a)
            a = parents[a]
        while b not in seen:
            b = parents[b]
        return b

    levels = Counter()
    for i, a in enumerate(leaves):
        for b in leaves[i + 1 :]:
            levels[depth(nearest(a, b))] += 1
    total = sum(levels.values())
    print(
        f"8. The made-up category tree: {len(parents)} categories, {len(leaves)} leaves, {total:,} pairs of leaves"
    )
    names = {0: "the root 'all'", 1: "a department", 2: "a group", 3: "a group inside a group"}
    for level in sorted(levels):
        print(f"   nearest common category is {names[level]:24} {levels[level]:>5,} pairs")


def main():
    print(f"Python {sys.version.split()[0]}")
    chain_text = part1_chain()
    root, text = part2_and_3_bst()
    part4_sizes(root, text)
    part5_array_form()
    part6_raised_limit(chain_text)
    part7_sklearn()
    part8_categories()


if __name__ == "__main__":
    main()
