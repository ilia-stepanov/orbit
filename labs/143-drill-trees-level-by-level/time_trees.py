"""Timings for 'Drill: trees level by level': recursion against a queue or a stack, on big trees.

How to run it, from the project folder (~/orbit); it takes about a minute and needs no database,
no graphics card and no internet:

    uv run python labs/143-drill-trees-level-by-level/time_trees.py

What the script does:
    1. The recursion limit. Python stops a chain of waiting calls at sys.getrecursionlimit()
       (1,000 by default). The script finds the deepest one-line tree (a "chain") that the
       recursive max depth can handle, shows the RecursionError on a chain of 100,000 nodes, and
       times the versions with a queue and with a stack on the same chain. Then, in a separate
       Python process (so that a crash could not take this script down), it raises the limit and
       tries the recursion on 100,000 and on 1,000,000 nodes.
    2. A big full tree: 2^20 - 1 = 1,048,575 nodes, every level full. It times level order,
       right side view and max depth (recursive and with a queue), and measures how many nodes
       wait in the queue (breadth-first) against on the stack (depth-first) at the worst moment,
       and the memory that takes (with tracemalloc, Python's own memory counter).
    3. A random tree of 1,000,000 nodes: its height, its diameter, and vertical order two ways
       (sort everything by column, row and value, against keeping the breadth-first order).
    4. The shop's made-up category tree of 'CTEs, subqueries and views', read from its SQL file:
       the nodes per level, the longest path between two categories, and the way up from one
       category to the root.

Every time is the median (the middle value after sorting) of 3 runs, because other programs
share this server. Pure Python, one thread: no library here starts threads of its own.

Words used below:
    node, root, leaf   one item of a tree / the top node / a node with no children
    chain              a tree in which every node has one child: one long line, depth n
    full tree          a tree in which every level is full: depth about log2(n)
    queue, stack       first in first out (collections.deque) / last in first out (a list)
    breadth-first      level by level, with a queue; depth-first: one branch to the bottom first
    diameter           the number of edges (links) on the longest path between two nodes
"""

import random
import re
import statistics
import subprocess
import sys
import time
import tracemalloc
from collections import defaultdict, deque
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
CATEGORY_SQL = PROJECT / "sql" / "017-ctes-subqueries-and-views" / "category_tree.sql"


class Node:
    """One node of a binary tree: a value and two links (None when there is no child)."""

    __slots__ = ("left", "right", "val")

    def __init__(self, val, left=None, right=None):
        self.val, self.left, self.right = val, left, right


# --- Making trees ---------------------------------------------------------------------------------


def chain(n):
    """n nodes in one line, each the left child of the one above (built bottom up, no recursion)."""
    root = None
    for val in range(n, 0, -1):
        root = Node(val, left=root)
    return root


def full_tree(levels):
    """A tree with every level full: 2^levels - 1 nodes, values 1, 2, 3, ... in level order."""
    root = Node(1)
    queue, val = deque([root]), 1
    while val < 2**levels - 1:
        node = queue.popleft()
        node.left, node.right = Node(val + 1), Node(val + 2)
        queue += [node.left, node.right]
        val += 2
    return root


def random_tree(n, seed):
    """A random binary tree of n nodes: each new node hangs on a free side chosen at random.

    (This gives trees shaped like a binary search tree filled with keys in random order: their
    height grows like log n, with a larger factor than a full tree.)
    """
    rng = random.Random(seed)
    root = Node(rng.randint(0, 99))
    free = [(root, "left"), (root, "right")]
    for _ in range(n - 1):
        i = rng.randrange(len(free))
        free[i], free[-1] = free[-1], free[i]  # swap the chosen one to the end: pop() is O(1)
        parent, side = free.pop()
        child = Node(rng.randint(0, 99))
        setattr(parent, side, child)
        free += [(child, "left"), (child, "right")]
    return root


# --- The functions that are timed (the same as the drill's) ---------------------------------------


def max_depth(node):
    """Recursion: 1 + the deeper subtree. Needs as many waiting calls as the tree is deep."""
    if node is None:
        return 0
    return 1 + max(max_depth(node.left), max_depth(node.right))


def max_depth_queue(root):
    """Breadth-first: count the levels with a queue. No recursion."""
    depth, queue = 0, deque([root] if root else [])
    while queue:
        depth += 1
        for _ in range(len(queue)):
            node = queue.popleft()
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
    return depth


def max_depth_stack(root):
    """Depth-first with a stack of (node, depth) pairs. No recursion."""
    best, stack = 0, [(root, 1)] if root else []
    while stack:
        node, depth = stack.pop()
        best = max(best, depth)
        if node.right:
            stack.append((node.right, depth + 1))
        if node.left:
            stack.append((node.left, depth + 1))
    return best


def level_order(root):
    """The values level by level, with a queue."""
    levels, queue = [], deque([root] if root else [])
    while queue:
        level = []
        for _ in range(len(queue)):
            node = queue.popleft()
            level.append(node.val)
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
        levels.append(level)
    return levels


def right_side_view(root):
    """The last value of every level."""
    view, queue = [], deque([root] if root else [])
    while queue:
        size = len(queue)
        for i in range(size):
            node = queue.popleft()
            if i == size - 1:
                view.append(node.val)
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
    return view


def vertical_sorted(root):
    """Vertical order, ties in a row and column by value (LeetCode 987): sort (col, row, val)."""
    found, queue = [], deque([(root, 0, 0)])
    while queue:
        node, row, col = queue.popleft()
        found.append((col, row, node.val))
        if node.left:
            queue.append((node.left, row + 1, col - 1))
        if node.right:
            queue.append((node.right, row + 1, col + 1))
    columns, last = [], None
    for col, _, val in sorted(found):
        if col != last:
            columns.append([])
            last = col
        columns[-1].append(val)
    return columns


def vertical_bfs(root):
    """Vertical order, ties in breadth-first order, left to right (LeetCode 314): no sort.

    Breadth-first already meets the nodes top to bottom, so appending to the list of each column
    keeps them in row order. O(n) instead of O(n log n).
    """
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


def diameter(root):
    """Edges on the longest path between two nodes: at each node, height(left) + height(right)."""
    best = 0

    def height(node):
        """Nodes on the longest way down from node; updates best on the way."""
        nonlocal best
        if node is None:
            return 0
        left, right = height(node.left), height(node.right)
        best = max(best, left + right)
        return 1 + max(left, right)

    height(root)
    return best


def widest_waiting(root, breadth_first):
    """Walk every node; return the most nodes that waited in the queue (or on the stack) at once."""
    waiting = deque([root])
    most = 1
    while waiting:
        node = waiting.popleft() if breadth_first else waiting.pop()
        for kid in (node.right, node.left):  # right first: on a stack, the left comes out first
            if kid:
                waiting.append(kid)
        most = max(most, len(waiting))
    return most


# --- Helpers --------------------------------------------------------------------------------------


def median_time(fn, *args, runs=3):
    """Run fn(*args) several times; return (the median time in milliseconds, the last result)."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        result = fn(*args)
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times), result


def peak_memory_mb(fn, *args):
    """The most memory Python held for new objects while fn ran, in MB (tracemalloc)."""
    tracemalloc.start()
    fn(*args)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak / 1e6


def deepest_chain_that_works():
    """Binary search for the largest n such that max_depth(chain(n)) does not raise."""
    lo, hi = 1, 5_000  # lo works, hi fails
    while hi - lo > 1:
        mid = (lo + hi) // 2
        try:
            max_depth(chain(mid))
            lo = mid
        except RecursionError:
            hi = mid
    return lo


RAISED_LIMIT = """
import sys, time
sys.path.insert(0, {folder!r})
from time_trees import chain, max_depth
n = {n}
sys.setrecursionlimit(n + 1_000)
tree = chain(n)
start = time.perf_counter()
depth = max_depth(tree)
print(f"{{depth}} {{(time.perf_counter() - start) * 1000:.1f}}")
"""


def recursion_with_raised_limit(n):
    """Run the recursive max depth on a chain of n nodes in a NEW Python process, with the limit
    raised to n + 1,000. Return its printed line, or what went wrong (a crash ends only it)."""
    code = RAISED_LIMIT.format(folder=str(Path(__file__).parent), n=n)
    # check=False: a failure must not raise here, we want to report it; capture_output and
    # text: keep what the process printed, as text, to read its answer or its last error line.
    done = subprocess.run([sys.executable, "-c", code], check=False, capture_output=True, text=True)
    if done.returncode != 0:
        last = (done.stderr.strip().splitlines() or ["no message"])[-1]
        return f"failed, exit code {done.returncode}: {last}"
    depth, ms = done.stdout.split()
    return f"depth {int(depth):,} in {float(ms):,.1f} ms"


def read_category_tree():
    """{category: parent} from the INSERT lines of category_tree.sql (no database needed)."""
    pair = re.compile(r"^\s*\('([a-z0-9_]+)', (?:NULL|'([a-z0-9_]+)')\)[,;]")
    parent_of = {}
    for line in CATEGORY_SQL.read_text().splitlines():
        match = pair.match(line)
        if match:
            parent_of[match.group(1)] = match.group(2)
    return parent_of


# --- The four parts -------------------------------------------------------------------------------


def part_1_recursion_limit():
    """Print the recursion limit, where the recursion breaks, and the queue and stack versions."""
    print(f"1. The recursion limit (Python {sys.version.split()[0]})")
    print(f"   sys.getrecursionlimit() = {sys.getrecursionlimit():,}")
    print(f"   deepest chain the recursive max_depth handles: {deepest_chain_that_works():,} nodes")
    tree = chain(100_000)
    try:
        max_depth(tree)
        print("   recursion on a chain of 100,000: no error")
    except RecursionError as error:
        print(f"   recursion on a chain of 100,000: RecursionError ({error})")
    ms, depth = median_time(max_depth_queue, tree)
    print(f"   with a queue (breadth-first):      depth {depth:,} in {ms:8.1f} ms")
    ms, depth = median_time(max_depth_stack, tree)
    print(f"   with a stack (depth-first):        depth {depth:,} in {ms:8.1f} ms")
    big = chain(1_000_000)
    ms, depth = median_time(max_depth_queue, big)
    print(f"   with a queue, chain of 1,000,000:  depth {depth:,} in {ms:8.1f} ms")
    del big
    for n in (100_000, 1_000_000):
        print(
            f"   recursion, limit raised to n + 1,000, n = {n:,}: {recursion_with_raised_limit(n)}"
        )


def part_2_full_tree():
    """Print the times of the walks on a full tree, and how many nodes wait in a queue or stack."""
    tree = full_tree(20)
    print("2. A full tree of 2^20 - 1 = 1,048,575 nodes (20 levels)")
    ms, levels = median_time(level_order, tree)
    print(
        f"   level order:             {ms:8.1f} ms, {len(levels)} levels, the last has {len(levels[-1]):,}"
    )
    ms, view = median_time(right_side_view, tree)
    print(f"   right side view:         {ms:8.1f} ms, {view[:4]} ... {view[-1]:,}")
    ms, depth = median_time(max_depth, tree)
    print(f"   max depth, recursion:    {ms:8.1f} ms, depth {depth}")
    ms, depth = median_time(max_depth_queue, tree)
    print(f"   max depth, queue:        {ms:8.1f} ms, depth {depth}")
    ms, depth = median_time(max_depth_stack, tree)
    print(f"   max depth, stack:        {ms:8.1f} ms, depth {depth}")
    print(
        f"   most nodes waiting at once: queue {widest_waiting(tree, True):,}, "
        f"stack {widest_waiting(tree, False):,}"
    )
    print(
        f"   memory of the walk (tracemalloc peak): queue {peak_memory_mb(widest_waiting, tree, True):.2f} MB, "
        f"stack {peak_memory_mb(widest_waiting, tree, False):.4f} MB"
    )


def part_3_random_tree():
    """Print the height, diameter and vertical order (two rules) of a random tree of a million."""
    tree = random_tree(1_000_000, seed=143)
    print("3. A random tree of 1,000,000 nodes (seed 143)")
    ms, depth = median_time(max_depth_queue, tree)
    print(f"   height (levels):         {depth}  ({ms:.1f} ms with a queue)")
    ms, view = median_time(right_side_view, tree)
    print(f"   right side view:         {len(view)} values, {ms:.1f} ms")
    ms, best = median_time(diameter, tree)
    print(
        f"   diameter (edges):        {best}  ({ms:.1f} ms, recursion {depth} calls deep at most)"
    )
    ms_sort, cols_sort = median_time(vertical_sorted, tree)
    ms_bfs, cols_bfs = median_time(vertical_bfs, tree)
    same = [sorted(c) for c in cols_sort] == [sorted(c) for c in cols_bfs]
    print(f"   vertical order, sort (col, row, value): {ms_sort:8.1f} ms, {len(cols_sort)} columns")
    print(f"   vertical order, breadth-first, no sort: {ms_bfs:8.1f} ms, {len(cols_bfs)} columns")
    differ = sum(a != b for a, b in zip(cols_sort, cols_bfs, strict=True))
    print(
        f"   same values per column: {same}; columns whose ORDER differs between the rules: {differ}"
    )


def part_4_category_tree():
    """Print the levels, the longest path and one way up of the shop's made-up category tree."""
    parent_of = read_category_tree()
    children = defaultdict(list)
    for child, parent in parent_of.items():
        if parent is not None:
            children[parent].append(child)
    print(
        f"4. The made-up category tree of 'CTEs, subqueries and views': {len(parent_of)} categories"
    )
    levels, queue = [], deque(["all"])
    while queue:
        level = [queue.popleft() for _ in range(len(queue))]
        for name in level:
            queue.extend(sorted(children[name]))
        levels.append(level)
    print(f"   nodes per level: {[len(level) for level in levels]}")

    best = 0  # the longest path between two categories, in edges: the two tallest children

    def height(name):
        """Nodes on the longest way down from name; updates best with the two tallest children."""
        nonlocal best
        heights = sorted((height(kid) for kid in children[name]), reverse=True) + [0, 0]
        best = max(best, heights[0] + heights[1])
        return 1 + heights[0]

    height("all")
    print(f"   longest path between two categories: {best} edges")
    way, name = [], "small_appliances"
    while parent_of[name] is not None:
        name = parent_of[name]
        way.append(name)
    print(f"   from small_appliances up to the root: {' > '.join(way)}")


if __name__ == "__main__":
    part_1_recursion_limit()
    part_2_full_tree()
    part_3_random_tree()
    part_4_category_tree()
