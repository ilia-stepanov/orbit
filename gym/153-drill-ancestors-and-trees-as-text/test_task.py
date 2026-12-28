"""Tests for the drill "ancestors and trees as text". They say when your lines in task.py are right.

Run:  uv run pytest gym/153-drill-ancestors-and-trees-as-text
      (add -k lca, -k parents, -k bst, -k serialize or -k deserialize to run one group)

What the tests check:
    1. lca() (gap 1): the classic examples of the interview question, a node that is its own
       ancestor, two nodes that hold the same value, and 2,000 random trees compared with a
       slow and clearly right answer (write both paths from the root, keep the last node they
       share).
    2. lca_with_parents() (gap 2): the same examples and random trees, two nodes of two
       different trees (no common ancestor), and a tree 5,000 levels deep.
    3. lca_bst() (gap 3): the classic examples, random search trees against the slow answer,
       and a search tree 5,000 levels deep, which a recursion could not walk.
    4. serialize() and deserialize() (gaps 4 and 5): the exact text of the example tree, the
       empty tree, one node, negative values, two trees of the same values but different shapes,
       and 2,000 random trees that must come back with the same shape and values (a round
       trip). Your text must also be the text of the ready serialize_iterative().
    5. The ready parts: lca_two_pointers(), lca_maybe_missing(), the iterative and the
       level-order forms, values that contain the separator, bst_from_preorder(), and the
       category tree read from its SQL file.

Words used below:
    pytest       the tool that finds the functions whose names start with test_ and runs them;
                 a test fails when one of its assert lines is false
    assert       "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    round trip   write a tree as text and read it back: the result must equal the start
    seed         the starting number of a random number generator: the same seed gives the same
                 "random" trees on every run, so a failure can be repeated
"""

import random

import pytest
import task

# --- Helpers: random trees and a slow, clearly right answer ---------------------------------------


def random_tree(n, rng, values=None):
    """A random binary tree of n nodes (values 0..n-1 in a random order unless given).

    Each new node goes into a random free place (a missing left or right child) of the tree
    built so far, so every shape can come out: deep chains, bushy trees, one-sided trees.
    Returns (root, list of all nodes). Parent pointers are set.
    """
    if n == 0:
        return None, []
    values = values if values is not None else rng.sample(range(n), n)
    root = task.TreeNode(values[0])
    nodes = [root]
    free = [(root, "left"), (root, "right")]  # places where a child could go
    for value in values[1:]:
        k = rng.randrange(len(free))
        free[k], free[-1] = free[-1], free[k]  # take a random free place out in O(1)
        parent, side = free.pop()
        node = task.TreeNode(value)
        setattr(parent, side, node)
        nodes.append(node)
        free += [(node, "left"), (node, "right")]
    return task.link_parents(root), nodes


def random_bst(n, rng):
    """A binary search tree of n different values, inserted in a random order."""
    values = rng.sample(range(10 * n), n)
    root = None
    for value in values:
        node = task.TreeNode(value)
        if root is None:
            root = node
            continue
        current = root
        while True:
            side = "left" if value < current.val else "right"
            child = getattr(current, side)
            if child is None:
                setattr(current, side, node)
                break
            current = child
    task.link_parents(root)
    return root, all_nodes(root)


def all_nodes(root):
    """Every node of the tree, in preorder (a loop with a stack)."""
    out, stack = [], [root]
    while stack:
        node = stack.pop()
        if node is not None:
            out.append(node)
            stack += [node.right, node.left]
    return out


def path_from_root(node):
    """[root, ..., node]: climb the parent pointers, then turn the list around."""
    path = []
    while node is not None:
        path.append(node)
        node = node.parent
    return path[::-1]


def slow_lca(p, q):
    """The last node that the two paths from the root share. Clearly right; O(h)."""
    answer = None
    for a, b in zip(path_from_root(p), path_from_root(q), strict=False):
        if a is not b:
            break
        answer = a
    return answer


def chain(n, side="right"):
    """A tree that is one long line of n nodes, values 0..n-1, each the `side` child of the last.

    With side="right" and increasing values it is also a (badly balanced) search tree.
    """
    root = node = task.TreeNode(0)
    for value in range(1, n):
        child = task.TreeNode(value)
        setattr(node, side, child)
        node = child
    return task.link_parents(root)


LEET = [3, 5, 1, 6, 2, 0, 8, None, None, 7, 4]  # LeetCode 236's example tree
LEET_BST = [6, 2, 8, 0, 4, 7, 9, None, None, 3, 5]  # LeetCode 235's example search tree


def nodes_by_value(root):
    return {node.val: node for node in all_nodes(root)}


# --- 1. lca(): gap 1 --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("a", "b", "want"), [(5, 1, 3), (5, 4, 5), (6, 4, 5), (7, 8, 3), (2, 2, 2)]
)
def test_lca_classic_examples(a, b, want):
    root = task.build(LEET)
    n = nodes_by_value(root)
    got = task.lca(root, n[a], n[b])
    assert got is n[want], (
        f"lca({a}, {b}) should be the node {want}, got {got}. "
        "A node counts as its own ancestor: lca(5, 4) is 5."
    )


def test_lca_compares_nodes_not_values():
    # Two different nodes hold the value 7: the answer depends on WHICH node is asked about.
    root = task.build([1, 7, 2, None, None, 7, 3])
    left7, right7, three = root.left, root.right.left, root.right.right
    assert task.lca(root, left7, three) is root, "compare nodes with 'is', not values with '=='"
    assert task.lca(root, right7, three) is root.right, "compare nodes with 'is', not values"


def test_lca_random_trees_against_slow_answer():
    rng = random.Random(153)
    for _ in range(2000):
        root, nodes = random_tree(rng.randint(1, 40), rng)
        p, q = rng.choice(nodes), rng.choice(nodes)
        assert task.lca(root, p, q) is slow_lca(p, q), (
            f"wrong answer for p={p.val}, q={q.val} on the tree {task.to_list(root)}"
        )


# --- 2. lca_with_parents(): gap 2 -------------------------------------------------------------


@pytest.mark.parametrize(
    ("a", "b", "want"), [(5, 1, 3), (5, 4, 5), (7, 4, 2), (6, 8, 3), (0, 0, 0)]
)
def test_parents_classic_examples(a, b, want):
    n = nodes_by_value(task.build(LEET))
    got = task.lca_with_parents(n[a], n[b])
    assert got is n[want], f"lca_with_parents({a}, {b}) should be the node {want}, got {got}"


def test_parents_random_trees_and_two_trees():
    rng = random.Random(1530)
    for _ in range(2000):
        _, nodes = random_tree(rng.randint(1, 40), rng)
        p, q = rng.choice(nodes), rng.choice(nodes)
        assert task.lca_with_parents(p, q) is slow_lca(p, q), f"wrong for p={p.val}, q={q.val}"
    one, two = task.build([1, 2, 3]), task.build([1, 2, 3])
    assert task.lca_with_parents(one.left, two.right) is None, (
        "nodes of two different trees share no ancestor: return None after the second climb"
    )


def test_parents_deep_tree():
    root = chain(5000, side="left")
    bottom = root
    while bottom.left is not None:
        bottom = bottom.left
    middle = task.find(root, 2500)
    assert task.lca_with_parents(bottom, middle) is middle
    assert task.lca_with_parents(bottom, root) is root


# --- 3. lca_bst(): gap 3 -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("a", "b", "want"), [(2, 8, 6), (2, 4, 2), (3, 5, 4), (0, 5, 2), (7, 9, 8)]
)
def test_bst_classic_examples(a, b, want):
    root = task.build(LEET_BST)
    n = nodes_by_value(root)
    got = task.lca_bst(root, n[a], n[b])
    assert got is n[want], f"lca_bst({a}, {b}) should be the node {want}, got {got}"
    got = task.lca_bst(root, n[b], n[a])
    assert got is n[want], f"lca_bst({b}, {a}): the order of p and q must not matter"


def test_bst_random_search_trees_against_slow_answer():
    rng = random.Random(15300)
    for _ in range(2000):
        root, nodes = random_bst(rng.randint(1, 60), rng)
        p, q = rng.choice(nodes), rng.choice(nodes)
        assert task.lca_bst(root, p, q) is slow_lca(p, q), f"wrong for p={p.val}, q={q.val}"


def test_bst_deep_tree_needs_a_loop():
    root = chain(5000, side="right")  # 0 -> 1 -> ... -> 4999, each the right child: a search tree
    n4000, n4500 = task.find(root, 4000), task.find(root, 4500)
    try:
        got = task.lca_bst(root, n4000, n4500)
    except RecursionError:
        pytest.fail("RecursionError: the tree is 5,000 levels deep; write lca_bst() as a loop")
    assert got is n4000


# --- 4. serialize() and deserialize(): gaps 4 and 5 ------------------------------------------------


def test_serialize_exact_text():
    assert task.serialize(task.build([1, 2, 3, None, None, 4, 5])) == "1,2,#,#,3,4,#,#,5,#,#"
    assert task.serialize(None) == "#", "the empty tree is a single marker"
    assert task.serialize(task.TreeNode(-7)) == "-7,#,#", "a leaf has two missing children"
    assert task.serialize(task.build([1, 2])) == "1,2,#,#,#"
    assert task.serialize(task.build([1, None, 2])) == "1,#,2,#,#", (
        "2 on the right must give a different text from 2 on the left: the markers keep the shape"
    )


def test_serialize_matches_the_iterative_version():
    rng = random.Random(7)
    for _ in range(300):
        root, _ = random_tree(rng.randint(0, 50), rng)
        assert task.serialize(root) == task.serialize_iterative(root)


def test_deserialize_example():
    tree = task.deserialize("1,2,#,#,3,4,#,#,5,#,#")
    assert task.to_list(tree) == [1, 2, 3, None, None, 4, 5]
    assert task.deserialize("#") is None, "'#' is the empty tree: return None"
    leaf = task.deserialize("-7,#,#")
    assert leaf is not None and leaf.val == -7 and leaf.left is None and leaf.right is None
    assert isinstance(leaf.val, int), "values come back as int"


def test_serialize_deserialize_round_trip_random_trees():
    rng = random.Random(42)
    for _ in range(2000):
        n = rng.randint(0, 40)
        root, _ = random_tree(n, rng, values=[rng.randint(-99, 99) for _ in range(n)])
        text = task.serialize(root)
        back = task.deserialize(text)
        assert task.same_tree(back, root), f"the round trip changed the tree written {text!r}"
        assert text.count("#") == n + 1, "a tree of n nodes has n + 1 missing children"


# --- 5. The ready parts ---------------------------------------------------------------------------


def test_two_pointers_and_maybe_missing():
    rng = random.Random(99)
    for _ in range(1000):
        root, nodes = random_tree(rng.randint(1, 30), rng)
        p, q = rng.choice(nodes), rng.choice(nodes)
        want = slow_lca(p, q)
        assert task.lca_two_pointers(p, q) is want
        assert task.lca_maybe_missing(root, p, q) is want
        stranger = task.TreeNode(p.val)  # same value, but not in the tree
        assert task.lca_maybe_missing(root, p, stranger) is None
    deep = chain(3000)
    assert task.lca_maybe_missing(deep, task.find(deep, 10), task.find(deep, 2999)).val == 10


def test_iterative_and_level_forms_round_trip():
    rng = random.Random(5)
    for _ in range(500):
        root, _ = random_tree(rng.randint(0, 40), rng)
        assert task.same_tree(task.deserialize_iterative(task.serialize_iterative(root)), root)
        assert task.same_tree(task.deserialize_level(task.serialize_level(root)), root)
    assert task.serialize_level(task.build([1, 2, 3, None, None, 4, 5])) == "1,2,3,#,#,4,5"
    deep = chain(100_000)  # far deeper than any recursion allows
    assert task.same_tree(task.deserialize_iterative(task.serialize_iterative(deep)), deep)
    with pytest.raises(ValueError):
        task.deserialize_iterative("1,#")  # too short: a marker is missing
    with pytest.raises(ValueError):
        task.deserialize_iterative("1,#,#,#")  # too long: a token left over


def test_markers_keep_the_shape_and_text_values():
    left, right = task.build([1, 2]), task.build([1, None, 2])
    assert task.preorder_without_markers(left) == task.preorder_without_markers(right) == "1,2"
    assert task.serialize_iterative(left) != task.serialize_iterative(right)
    named = task.TreeNode("home, garden", task.TreeNode("#1"), task.TreeNode(""))
    named.left.right = task.TreeNode("12:3,#")
    back = task.deserialize_text(task.serialize_text(named))
    assert task.same_tree(back, named), "values with ',', '#', ':' or nothing inside"
    rng = random.Random(3)
    for _ in range(300):
        n = rng.randint(0, 30)
        texts = ["".join(rng.choice("ab,#:1 ") for _ in range(rng.randint(0, 6))) for _ in range(n)]
        root, _ = random_tree(n, rng, values=texts)
        assert task.same_tree(task.deserialize_text(task.serialize_text(root)), root)


def test_bst_from_preorder():
    rng = random.Random(11)
    for _ in range(500):
        root, _ = random_bst(rng.randint(0, 50), rng)
        values = [node.val for node in all_nodes(root)]  # preorder values, no markers
        assert task.same_tree(task.bst_from_preorder(values), root)


def test_category_tree():
    parents = task.read_category_tree()
    assert len(parents) == 97 and parents["all"] is None
    assert task.lca_categories(parents, "small_appliances", "housewares") == "kitchen"
    assert task.lca_categories(parents, "small_appliances", "auto") == "all"
    assert task.category_tree_from_text(task.category_tree_to_text(parents)) == parents
