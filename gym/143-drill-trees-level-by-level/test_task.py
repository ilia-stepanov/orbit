"""Tests for the drill "trees level by level". They say when your lines in task.py are right.

Run:  uv run pytest gym/143-drill-trees-level-by-level
      (add -k level, -k right, -k vertical, -k inorder or -k diameter to run one group)

What the tests check:
    1. build_tree() and chain() (ready: these pass before you start).
    2. level_order(): hand-made cases, 2,000 random trees against a slow version that walks the
       tree depth-first and files each value under its depth, and a chain of 100,000 nodes.
    3. right_side_view(): hand-made cases (a left child can be seen from the right) and random
       trees against the last value of every level of the slow version.
    4. vertical_order(): hand-made cases (two nodes in the same row and column are ordered by
       value) and random trees with repeated values against a slow version.
    5. inorder_iterative(): random trees against the recursive inorder(), a binary search tree
       comes out sorted, and a chain of 100,000 nodes gives no RecursionError.
    6. diameter(): hand-made cases (the longest path need not pass through the root) and random
       trees against a slow version that measures the distance between every pair of nodes.
    7. The ready parts: the other traversals, max depth, and the shop's category tree.

Words used below:
    pytest       the tool that finds the functions whose names start with test_ and runs them;
                 a test fails when one of its assert lines is false
    assert       "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    brute force  trying every possibility; slow but clearly right, so it is the reference
    seed         the starting number of a random number generator: the same seed gives the same
                 "random" trees on every run, so a failure can be repeated
"""

import random
from collections import deque

import pytest
import task

# --- Random trees and slow references -------------------------------------------------------------


def random_tree(rng, n, low=0, high=9):
    """A random binary tree of n nodes with values from low to high (repeats allowed).

    Each new node is hung on a free side (left or right) of a node chosen at random among those
    that still have one, so every shape can come out: lines, bushes, and everything between.
    """
    if n == 0:
        return None
    root = task.TreeNode(rng.randint(low, high))
    free = [(root, "left"), (root, "right")]  # (node, side) pairs with no child yet
    for _ in range(n - 1):
        parent, side = free.pop(rng.randrange(len(free)))
        child = task.TreeNode(rng.randint(low, high))
        setattr(parent, side, child)
        free += [(child, "left"), (child, "right")]
    return root


def slow_levels(root):
    """Level order the other way round: depth-first (preorder), filing each value under its
    depth. Preorder meets the nodes of one level from left to right, so the lists agree."""
    levels = []

    def walk(node, depth):
        if node is None:
            return
        if depth == len(levels):
            levels.append([])
        levels[depth].append(node.val)
        walk(node.left, depth + 1)
        walk(node.right, depth + 1)

    walk(root, 0)
    return levels


def slow_vertical(root):
    """Vertical order by recursion: collect (column, row, value) for every node, sort, group."""
    found = []

    def walk(node, row, col):
        if node:
            found.append((col, row, node.val))
            walk(node.left, row + 1, col - 1)
            walk(node.right, row + 1, col + 1)

    walk(root, 0, 0)
    columns = {}
    for col, _, val in sorted(found):
        columns.setdefault(col, []).append(val)
    return [columns[col] for col in sorted(columns)]


def slow_diameter(root):
    """The longest path by brute force: turn the tree into a map of neighbors (links both ways),
    then walk breadth-first from EVERY node and keep the largest distance. O(n^2)."""
    neighbors = {}
    stack = [root] if root else []
    while stack:
        node = stack.pop()
        neighbors.setdefault(node, [])
        for kid in (node.left, node.right):
            if kid:
                neighbors[node].append(kid)
                neighbors.setdefault(kid, []).append(node)
                stack.append(kid)
    best = 0
    for start in neighbors:
        dist = {start: 0}
        queue = deque([start])
        while queue:
            node = queue.popleft()
            for other in neighbors[node]:
                if other not in dist:
                    dist[other] = dist[node] + 1
                    queue.append(other)
        best = max(best, *dist.values())
    return best


def bst_from(values):
    """A binary search tree: smaller values go left, bigger or equal ones go right."""
    root = None
    for val in values:
        if root is None:
            root = task.TreeNode(val)
            continue
        node = root
        while True:
            side = "left" if val < node.val else "right"
            if getattr(node, side) is None:
                setattr(node, side, task.TreeNode(val))
                break
            node = getattr(node, side)
    return root


# --- 1. The ready helpers -------------------------------------------------------------------------


def test_build_tree_reads_the_level_order_notation():
    root = task.build_tree([3, 9, 20, None, None, 15, 7])
    assert root.val == 3 and root.left.val == 9 and root.right.val == 20
    assert root.left.left is None and root.left.right is None
    assert root.right.left.val == 15 and root.right.right.val == 7
    assert task.build_tree([]) is None and task.build_tree([None]) is None


def test_chain_is_one_long_line():
    root = task.chain(5)
    values = []
    while root:
        assert root.right is None
        values.append(root.val)
        root = root.left
    assert values == [1, 2, 3, 4, 5]


# --- 2. Gap 1: level order ------------------------------------------------------------------------


def test_level_order_by_hand():
    assert task.level_order(None) == [], "an empty tree has no levels"
    assert task.level_order(task.TreeNode(7)) == [[7]]
    assert task.level_order(task.build_tree([3, 9, 20, None, None, 15, 7])) == [
        [3],
        [9, 20],
        [15, 7],
    ]
    assert task.level_order(task.build_tree([1, 2, 3, 4, None, None, 5])) == [
        [1],
        [2, 3],
        [4, 5],
    ], "4 is under 2 and 5 under 3: one level, read from left to right"


def test_level_order_random_trees():
    rng = random.Random(143)
    for _ in range(2000):
        root = random_tree(rng, rng.randint(0, 30))
        assert task.level_order(root) == slow_levels(root)


def test_level_order_deep_chain():
    levels = task.level_order(task.chain(100_000))
    assert len(levels) == 100_000 and levels[-1] == [100_000], (
        "one node per level, no recursion needed"
    )


# --- 3. Gap 2: right side view --------------------------------------------------------------------


def test_right_side_view_by_hand():
    assert task.right_side_view(None) == []
    assert task.right_side_view(task.build_tree([1, 2, 3, None, 5, None, 4])) == [1, 3, 4]
    assert task.right_side_view(task.build_tree([1, 2, 3, 4])) == [1, 3, 4], (
        "4 is a LEFT child, but nothing stands to its right on its level: it is seen"
    )
    assert task.right_side_view(task.chain(4)) == [1, 2, 3, 4], "a line to the left is seen whole"


def test_right_side_view_random_trees():
    rng = random.Random(1430)
    for _ in range(2000):
        root = random_tree(rng, rng.randint(0, 30))
        assert task.right_side_view(root) == [level[-1] for level in slow_levels(root)]


# --- 4. Gap 3: vertical order ---------------------------------------------------------------------


def test_vertical_order_by_hand():
    assert task.vertical_order(None) == []
    assert task.vertical_order(task.build_tree([3, 9, 20, None, None, 15, 7])) == [
        [9],
        [3, 15],
        [20],
        [7],
    ]
    assert task.vertical_order(task.build_tree([1, 2, 3, 4, 6, 5, 7])) == [
        [4],
        [2],
        [1, 5, 6],
        [3],
        [7],
    ], "6 and 5 are in the same row and column: they go by value, 5 before 6"
    assert task.vertical_order(
        task.build_tree([1, 2, None, 3, 4, 5, None, None, 6, 7, None, None, 8])
    ) == [
        [7],
        [5],
        [3],
        [2],
        [1, 4],
        [6],
        [8],
    ], "inside a column, top to bottom: 1 (row 0) before 4 (row 2)"


def test_vertical_order_random_trees():
    rng = random.Random(14300)
    for _ in range(2000):
        root = random_tree(rng, rng.randint(0, 30), 0, 3)  # few values: many ties
        assert task.vertical_order(root) == slow_vertical(root)


# --- 5. Gap 4: inorder with a stack ---------------------------------------------------------------


def test_inorder_iterative_by_hand():
    assert task.inorder_iterative(None) == []
    assert task.inorder_iterative(task.build_tree([4, 2, 6, 1, 3, 5, 7])) == [1, 2, 3, 4, 5, 6, 7]


def test_inorder_iterative_random_trees():
    rng = random.Random(143000)
    for _ in range(2000):
        root = random_tree(rng, rng.randint(0, 30))
        assert task.inorder_iterative(root) == task.inorder(root)
    values = [rng.randint(0, 1000) for _ in range(500)]
    assert task.inorder_iterative(bst_from(values)) == sorted(values), (
        "a search tree comes out sorted"
    )


def test_inorder_iterative_deep_chain():
    assert task.inorder_iterative(task.chain(100_000))[:3] == [100_000, 99_999, 99_998], (
        "the deepest node comes first, and no RecursionError"
    )
    assert task.inorder_iterative(task.chain(100_000, side="right"))[:3] == [1, 2, 3]


# --- 6. Gap 5: diameter ---------------------------------------------------------------------------


def test_diameter_by_hand():
    assert task.diameter(None) == 0
    assert task.diameter(task.TreeNode(1)) == 0, "one node: no edge"
    assert task.diameter(task.build_tree([1, 2])) == 1
    assert task.diameter(task.build_tree([1, 2, 3, 4, 5])) == 3, (
        "4-2-1-3: three edges, not four nodes"
    )
    assert (
        task.diameter(task.build_tree([1, 2, None, 3, 4, 5, None, None, 6, 7, None, None, 8])) == 6
    ), "the longest path 7-5-3-2-4-6-8 bends at 2 and never touches the root"


def test_diameter_random_trees():
    rng = random.Random(1430000)
    for _ in range(1000):
        root = random_tree(rng, rng.randint(0, 25))
        assert task.diameter(root) == slow_diameter(root)


# --- 7. The ready parts ---------------------------------------------------------------------------


def test_other_traversals_agree():
    rng = random.Random(7)
    for _ in range(500):
        root = random_tree(rng, rng.randint(0, 30))
        assert task.preorder_iterative(root) == task.preorder(root)
        assert task.postorder_iterative(root) == task.postorder(root)
        assert task.max_depth(root) == task.max_depth_iterative(root) == len(slow_levels(root))


def test_recursion_limit_on_a_deep_chain():
    with pytest.raises(RecursionError):
        task.max_depth(task.chain(100_000))
    assert task.max_depth_iterative(task.chain(100_000)) == 100_000


def test_category_tree():
    parent_of = task.read_category_tree()
    assert len(parent_of) == 97
    children = task.children_map(parent_of)
    levels = task.category_levels(children)
    assert [len(level) for level in levels] == [1, 6, 23, 62, 5], "the rounds of the recursive CTE"
    assert task.ancestors(parent_of, "small_appliances") == ["appliances", "kitchen", "home", "all"]
    under_home = task.descendants(children, "home")
    assert len(under_home) == len(set(under_home)) == 30
    assert "small_appliances" in under_home and "home" not in under_home


def test_category_walks_survive_a_loop():
    parent_of = {"all": None, "a": "all", "b": "a"}
    children = task.children_map(parent_of)
    children["b"] = ["a"]  # bad data: b claims a as its child, a loop a -> b -> a
    assert task.category_levels(children) == [["all"], ["a"], ["b"]], "seen names stop the loop"
    with pytest.raises(ValueError, match="loop"):
        task.ancestors({"a": "b", "b": "a"}, "a")
