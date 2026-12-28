"""Drill: trees level by level. Fill the five gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/143-drill-trees-level-by-level

Then run the whole file, to see the small trees of the page and the shop's category tree:

    uv run python gym/143-drill-trees-level-by-level/task.py

This page is about the tree of computer science, a way to store data (nodes linked to their
children), and NOT about the decision tree of 'A decision tree: the best question'.

What the file does:
    1. TreeNode is one node of a binary tree. build_tree() makes a tree from the usual interview
       notation, a list read level by level with None for a missing child (ready). chain() makes
       a tree that is one long line, the worst case for recursion (ready).
    2. Breadth-first: level_order() reads the tree one level at a time with a queue (gap 1).
       right_side_view() keeps the last value of every level (gap 2). vertical_order() groups the
       nodes by column, top to bottom (gap 3). max_depth_iterative() counts the levels (ready).
    3. Depth-first: preorder(), inorder() and postorder() with recursion (ready),
       preorder_iterative() and postorder_iterative() with a stack (ready), and
       inorder_iterative() with a stack (gap 4). max_depth() with recursion (ready).
    4. diameter(): the number of edges on the longest path between any two nodes (gap 5).
    5. A tree that is not binary: the made-up category tree of 'CTEs, subqueries and views', read
       from its SQL file (no database needed). category_levels() reads it level by level,
       descendants() finds everything under one category, ancestors() walks up to the root
       (all ready).
    6. main() prints everything.

Words used below:
    node            one item of the tree: a value and links to its children
    root            the top node, the only one with no parent
    child, parent   a node directly below another one / the node directly above it
    leaf            a node with no children
    level, depth    the root is at depth 0 (level 0), its children at depth 1, and so on
    binary tree     a tree in which every node has at most two children, left and right
    queue           first in, first out: collections.deque, append() at the back, popleft()
                    from the front, both O(1). (list.pop(0) is O(n): every item moves.)
    stack           last in, first out: a Python list, append() on top and pop() from the top
    breadth-first   visit the nodes level by level, nearest first (a queue does it)
    depth-first     go down one branch to the bottom before trying the next (recursion or a
                    stack does it)
"""

import re
from collections import defaultdict, deque
from pathlib import Path

# --- 1. The node, and two ways to make a tree -----------------------------------------------------


class TreeNode:
    """One node of a binary tree: a value and two links, left and right (None when missing)."""

    __slots__ = ("left", "right", "val")  # fixed fields: less memory for big trees

    def __init__(self, val, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self):
        return f"TreeNode({self.val!r})"


def build_tree(values):
    """Make a binary tree from a list read level by level, with None for a missing child.
    (Ready.)

    In:  a list such as [3, 9, 20, None, None, 15, 7]: the root 3; its children 9 and 20; then the
         children of 9 (None, None: it has none) and of 20 (15 and 7). The children of a missing
         node are not written. This is the notation of LeetCode, the best-known site of
         interview puzzles.
    Out: the root TreeNode, or None for an empty list (or [None]).
    It uses a queue, not recursion, so it can build a tree 100,000 levels deep. Time O(n).
    """
    if not values or values[0] is None:
        return None
    root = TreeNode(values[0])
    waiting = deque([root])  # nodes whose children have not been read yet, in level order
    i = 1
    while waiting and i < len(values):
        node = waiting.popleft()
        if i < len(values) and values[i] is not None:  # the left child
            node.left = TreeNode(values[i])
            waiting.append(node.left)
        i += 1
        if i < len(values) and values[i] is not None:  # the right child
            node.right = TreeNode(values[i])
            waiting.append(node.right)
        i += 1
    return root


def chain(n, side="left"):
    """A tree that is one line of n nodes, each the only child of the one above. (Ready.)

    Values 1, 2, ..., n from the top. side="left" hangs every child on the left.
    This degenerate tree has depth n: the worst case for recursion.
    """
    root = None
    for val in range(n, 0, -1):  # build from the bottom up, so no recursion is needed
        root = TreeNode(val, left=root) if side == "left" else TreeNode(val, right=root)
    return root


# --- 2. Breadth-first: level by level, with a queue -----------------------------------------------


def level_order(root) -> list[list]:
    """The values of the tree, one list per level, each level from left to right.

    Example: [3, 9, 20, None, None, 15, 7] -> [[3], [9, 20], [15, 7]].
    Time O(n): every node enters and leaves the queue once. Memory O(w), w = the widest level.
    """
    levels = []
    if root is None:
        return levels
    # YOUR CODE (gap 1, about 10 lines): start a queue holding the root, queue = deque([root]).
    #   While the queue is not empty, the nodes in it are exactly one level. Remember how many
    #   there are (size = len(queue)), then popleft() that many nodes: put each value into a list
    #   for this level, and append its left child and its right child (those that are not None)
    #   to the back of the queue. They belong to the next level and wait behind the nodes of this
    #   one. After the size nodes, append the list to levels.
    return levels


def right_side_view(root) -> list:
    """The values you see when you look at the tree from the right: the LAST node of each level.

    Example: [1, 2, 3, 4] -> [1, 3, 4]. The 4 is a LEFT child of 2, and yet it is seen, because
    nothing stands to its right on its level. Following right links only would give [1, 3].
    Time O(n), memory O(w).
    """
    view = []
    if root is None:
        return view
    # YOUR CODE (gap 2, about 10 lines): the queue and the loop of gap 1, but instead of keeping
    #   the whole level, remember only the value of the last node popped in each level (the one
    #   at position size - 1), and append it to view.
    return view


def vertical_order(root) -> list[list]:
    """The values column by column, from the leftmost column to the rightmost.

    Columns: the root is in column 0, a left child one column to the left (column - 1), a right
    child one column to the right (column + 1). Rows: the root is in row 0, children one row
    lower. Inside a column, values go top to bottom (by row); two nodes in the SAME row and the
    SAME column are ordered by value (the rule of LeetCode 987, "Vertical Order Traversal of a
    Binary Tree").
    Example: [3, 9, 20, None, None, 15, 7] -> [[9], [3, 15], [20], [7]].
    Time O(n log n) for the sort, memory O(n).
    """
    if root is None:
        return []
    columns = []  # the answer: one list of values per column, leftmost column first
    # YOUR CODE (gap 3, about 14 lines): the same queue, but every item carries its row and
    #   column: start with queue = deque([(root, 0, 0)]) and found = [] for the
    #   (column, row, value) of every node. Pop (node, row, col), record (col, row, node.val) in
    #   found, and append the children with row + 1 and col - 1 (left) or col + 1 (right). Then
    #   sort found (tuples sort by column, then row, then value) and cut it into one list per
    #   column: when the column changes, append a new empty list to columns; add each value to
    #   columns[-1].
    return columns


def max_depth_iterative(root) -> int:
    """The number of levels (a tree of one node has depth 1, an empty tree 0). (Ready.)

    The level loop of level_order, counting levels instead of keeping values. No recursion,
    so a chain of a million nodes is fine. Time O(n), memory O(w).
    """
    depth = 0
    queue = deque([root] if root else [])
    while queue:
        depth += 1
        for _ in range(len(queue)):
            node = queue.popleft()
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
    return depth


# --- 3. Depth-first: recursion, and the same with a stack -----------------------------------------


def preorder(root) -> list:
    """Node, then its left subtree, then its right subtree (recursion; ready). Time O(n), memory
    O(h) for the waiting calls, h = the height of the tree."""
    if root is None:
        return []
    return [root.val, *preorder(root.left), *preorder(root.right)]


def inorder(root) -> list:
    """Left subtree, then the node, then the right subtree (recursion; ready). On a binary search
    tree this gives the values in sorted order."""
    if root is None:
        return []
    return [*inorder(root.left), root.val, *inorder(root.right)]


def postorder(root) -> list:
    """Left subtree, then right subtree, then the node (recursion; ready). A node comes after all
    its children: the order for "compute the children first", such as sizes and heights."""
    if root is None:
        return []
    return [*postorder(root.left), *postorder(root.right), root.val]


def max_depth(root) -> int:
    """The number of levels, by recursion: 1 + the deeper of the two subtrees (ready).

    Base case: an empty tree has depth 0. Raises RecursionError on a chain deeper than Python's
    limit of about 1,000 waiting calls (sys.getrecursionlimit()).
    """
    if root is None:
        return 0
    return 1 + max(max_depth(root.left), max_depth(root.right))


def preorder_iterative(root) -> list:
    """Preorder with a stack instead of recursion (ready). Time O(n), memory O(h).

    Push the right child BEFORE the left one: the stack gives back the last one pushed first,
    so the left subtree is visited first, as in the recursive version.
    """
    out = []
    stack = [root] if root else []
    while stack:
        node = stack.pop()
        out.append(node.val)
        if node.right:
            stack.append(node.right)
        if node.left:
            stack.append(node.left)
    return out


def inorder_iterative(root) -> list:
    """Inorder (left, node, right) with a stack instead of recursion: works on a chain of
    100,000 nodes, where inorder() raises RecursionError.

    Example: [4, 2, 6, 1, 3, 5, 7] -> [1, 2, 3, 4, 5, 6, 7].
    Time O(n): every node is pushed once and popped once. Memory O(h).
    """
    out = []
    # YOUR CODE (gap 4, about 9 lines): start with an empty stack and node = root. Repeat while
    #   node is not None or the stack is not empty:
    #   first go as far LEFT as you can, pushing every node you pass on the stack (they wait for
    #   their left subtree to finish). When node is None, pop the top: its left side is done, so
    #   put its value into out, then continue with its RIGHT child (node = popped.right).
    return out


def postorder_iterative(root) -> list:
    """Postorder with a stack (ready): visit node, right, left (a preorder with the sides
    swapped), then reverse the list, which gives left, right, node. Time O(n), memory O(n)."""
    out = []
    stack = [root] if root else []
    while stack:
        node = stack.pop()
        out.append(node.val)
        if node.left:
            stack.append(node.left)
        if node.right:
            stack.append(node.right)
    return out[::-1]


# --- 4. The diameter: the longest path between two nodes ------------------------------------------


def diameter(root) -> int:
    """The number of EDGES (links) on the longest path between any two nodes.

    The longest path bends at some node: it goes down into the left subtree and down into the
    right subtree. At a node, the longest path that bends there has
    height(left) + height(right) edges, where height(t) is the number of NODES on the longest
    way down from t (0 for an empty tree). It does not have to pass through the root.
    Example: [1, 2, 3, 4, 5] -> 3 (the path 4-2-1-3).
    Time O(n): each node is visited once (postorder). Memory O(h) for the recursion.
    """
    best = 0

    def height(node) -> int:
        """Nodes on the longest way down from node; updates best on the way."""
        nonlocal best  # best belongs to diameter(); nonlocal lets this inner function change it
        # YOUR CODE (gap 5, about 5 lines): an empty tree has height 0. Otherwise compute the
        #   heights of the left and the right subtrees (two recursive calls), make best the larger
        #   of best and left + right (the path that bends at this node), and return
        #   1 + the larger of left and right.
        return 0

    height(root)
    return best


# --- 5. A tree that is not binary: the shop's made-up category tree --------------------------------

CATEGORY_SQL = (
    Path(__file__).resolve().parents[2]
    / "sql"
    / "017-ctes-subqueries-and-views"
    / "category_tree.sql"
)
# One row of the INSERT in category_tree.sql: ('child', 'parent') or ('all', NULL).
PAIR = re.compile(r"^\s*\('([a-z0-9_]+)', (?:NULL|'([a-z0-9_]+)')\)[,;]")


def read_category_tree(path=CATEGORY_SQL) -> dict:
    """Read the 97 (category, parent) pairs of 'CTEs, subqueries and views' from its SQL file,
    as text (no database needed). Out: {category: parent}, the root 'all' has parent None."""
    parent_of = {}
    for line in Path(path).read_text().splitlines():
        match = PAIR.match(line)
        if match:
            child, parent = match.groups()
            parent_of[child] = parent
    return parent_of


def children_map(parent_of) -> dict:
    """Turn {child: parent} into {parent: [children, sorted by name]}: the shape a walk DOWN
    needs. One pass over the pairs, O(n) (plus the sorts of the small lists)."""
    children = defaultdict(list)  # a missing parent starts with an empty list
    for child, parent in parent_of.items():
        if parent is not None:
            children[parent].append(child)
    return {parent: sorted(kids) for parent, kids in children.items()}


def category_levels(children, root="all") -> list[list]:
    """The category tree level by level: the same queue as level_order, but a node may have any
    number of children. A set of seen names stops a walk that would go round a loop in bad
    data. Time O(n), memory O(w)."""
    levels = []
    seen = {root}
    queue = deque([root])
    while queue:
        level = []
        for _ in range(len(queue)):
            name = queue.popleft()
            level.append(name)
            for kid in children.get(name, []):
                if kid not in seen:  # bad data could link back up: never visit twice
                    seen.add(kid)
                    queue.append(kid)
        levels.append(level)
    return levels


def descendants(children, name) -> list:
    """Everything under one category, its children, their children and so on (depth-first,
    with a stack; ready). Out: the names in preorder. Time O(size of that subtree)."""
    out = []
    stack = list(reversed(children.get(name, [])))  # reversed: pop gives the first name first
    while stack:
        current = stack.pop()
        out.append(current)
        stack.extend(reversed(children.get(current, [])))
    return out


def ancestors(parent_of, name) -> list:
    """The way up from a category to the root: its parent, the parent's parent, ... (ready).
    Like a class in Python that inherits from a class that inherits from another one. A set of
    seen names raises an error on a loop instead of walking forever. Time O(depth)."""
    out = []
    seen = {name}
    while parent_of.get(name) is not None:
        name = parent_of[name]
        if name in seen:
            raise ValueError(f"loop in the tree at {name!r}")
        seen.add(name)
        out.append(name)
    return out


# --- 6. Run everything ----------------------------------------------------------------------------


def main() -> None:
    """Print every function's answer on the page's small trees and on the category tree."""
    examples = {
        "A": [3, 9, 20, None, None, 15, 7],
        "B": [1, 2, 3, None, 5, None, 4],
        "C": [1, 2, 3, 4],
        "D": [1, 2, 3, 4, 6, 5, 7],
        "E": [1, 2, None, 3, 4, 5, None, None, 6, 7, None, None, 8],
    }
    for name, values in examples.items():
        root = build_tree(values)
        print(f"tree {name}: {values}")
        print(f"  level order:      {level_order(root)}")
        print(f"  right side view:  {right_side_view(root)}")
        print(f"  vertical order:   {vertical_order(root)}")
        print(f"  preorder {preorder(root)}, inorder {inorder(root)}, postorder {postorder(root)}")
        print(f"  max depth: {max_depth(root)}; diameter (edges): {diameter(root)}")

    deep = chain(100_000)
    print("a chain of 100,000 nodes, each the left child of the one above")
    try:
        max_depth(deep)
    except RecursionError as error:
        print(f"  max_depth (recursion):  RecursionError: {error}")
    print(f"  max_depth_iterative:    {max_depth_iterative(deep):,}")
    print(f"  inorder_iterative: first values {inorder_iterative(deep)[:3]} (the bottom first)")

    parent_of = read_category_tree()
    children = children_map(parent_of)
    levels = category_levels(children)
    print(f"the category tree of 'CTEs, subqueries and views': {len(parent_of)} categories")
    print(f"  nodes per level: {[len(level) for level in levels]}")
    print(f"  level 1 (the departments): {levels[1]}")
    print(f"  the last name of every level: {[level[-1] for level in levels]}")
    under_home = descendants(children, "home")
    print(f"  under 'home': {len(under_home)} categories, first {under_home[:4]}")
    print(f"  from 'small_appliances' up to the root: {ancestors(parent_of, 'small_appliances')}")


if __name__ == "__main__":
    main()
