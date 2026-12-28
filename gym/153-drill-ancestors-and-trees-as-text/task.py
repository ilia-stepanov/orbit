"""Drill: ancestors and trees as text. Fill the five gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/153-drill-ancestors-and-trees-as-text

Then run the whole file, to see the answers on small trees and on the shop's category tree:

    uv run python gym/153-drill-ancestors-and-trees-as-text/task.py

What the file does:
    0. TreeNode, build() and to_list(): a small binary tree of our own, and a builder from a
       list written level by level, with None for a missing child (the format of LeetCode, the
       best-known site of interview puzzles). build() also sets every node's parent pointer.
    1. The lowest common ancestor in any binary tree, three ways:
       lca()               one walk down and back up, by recursion            (gap 1)
       lca_with_parents()  climb from p and remember its ancestors in a set   (gap 2)
       lca_two_pointers()  two pointers that swap starts, like two linked lists that meet (ready)
       lca_maybe_missing() the same question when p or q may not be in the tree        (ready)
    2. The lowest common ancestor in a binary search tree, by walking down once (gap 3).
    3. A tree as one line of text and back:
       serialize(), deserialize()  preorder with a null marker, by recursion   (gaps 4 and 5)
       serialize_iterative(), deserialize_iterative()  the same text with a stack of our own,
                                   for trees too deep for recursion                    (ready)
       serialize_level(), deserialize_level()  level by level, LeetCode's format       (ready)
       preorder_without_markers()  the form that loses the shape                       (ready)
       serialize_text(), deserialize_text()  values that may contain the separator     (ready)
       bst_from_preorder()         a search tree needs no null markers                 (ready)
    4. Orbit: the made-up category tree of 'CTEs, subqueries and views', read from its SQL
       file (no database needed): the nearest group that holds two categories, and the whole
       tree as one line of text and back (ready).
    5. main() prints all of it.

Words used below:
    binary tree     every node has at most two children, a left one and a right one
    root, leaf      the root is the top node (no parent); a leaf has no children
    parent pointer  an arrow from a node up to its parent (None for the root)
    ancestor        the node itself, its parent, its parent's parent, ... up to the root.
                    In this drill a node counts as its own ancestor (the usual convention).
    lowest common   of two nodes p and q: the deepest node that is an ancestor of both.
    ancestor (LCA)  In a family tree: the closest relative that both people descend from.
    binary search   a binary tree in which, at every node, all values on the left are smaller
    tree (BST)      and all values on the right are bigger
    preorder        visit a node first, then its whole left subtree, then its whole right one
    null marker     a token, here "#", written where a child is missing
    serialize       turn a structure in memory into text (or bytes) that can be saved or sent;
                    deserialize turns the text back into the same structure
    recursion       a function that calls itself on a smaller part of the input
    O(n), O(h)      the work grows like the number of nodes n, or like the height h (the number
                    of steps on the longest path from the root down to a leaf)
"""

import re
from collections import deque
from pathlib import Path

# --- 0. A small binary tree of our own -----------------------------------------------------------


class TreeNode:
    """One node: a value, two children and a pointer up to the parent. (Ready.)

    __slots__ fixes the four fields, which makes each node smaller in memory.
    Two nodes are equal only if they are the same object (Python's default), so a node can go
    into a set or be a dict key even when two nodes hold the same value.
    """

    __slots__ = ("left", "parent", "right", "val")

    def __init__(self, val, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right
        self.parent = None  # set by build() and link_parents(); None for the root

    def __repr__(self) -> str:
        return f"TreeNode({self.val!r})"


def link_parents(root: TreeNode | None) -> TreeNode | None:
    """Set the parent pointer of every node below `root` (the root's stays None). (Ready.)

    A loop with a stack of our own instead of recursion, so it works on very deep trees.
    In: the root (or None). Out: the same root.
    """
    stack = [root] if root is not None else []
    while stack:
        node = stack.pop()
        for child in (node.left, node.right):
            if child is not None:
                child.parent = node
                stack.append(child)
    return root


def build(values: list) -> TreeNode | None:
    """A level-order list with None for a missing child -> the tree, with parents set. (Ready.)

    The format of LeetCode: [3, 5, 1, 6, 2, 0, 8, None, None, 7, 4] is

                3
             /     \\
            5       1
           / \\     / \\
          6   2   0   8
             / \\
            7   4

    The list gives the children of the nodes one level after another, left to right, and
    writes children only for nodes that exist: 6 has no children, so its two places are the
    two Nones, and the next values, 7 and 4, belong to 2. Trailing Nones may be left out.
    """
    if not values or values[0] is None:
        return None
    root = TreeNode(values[0])
    waiting = deque([root])  # nodes whose children have not been read yet, in order
    i = 1
    while waiting and i < len(values):
        node = waiting.popleft()
        if i < len(values) and values[i] is not None:
            node.left = TreeNode(values[i])
            waiting.append(node.left)
        i += 1
        if i < len(values) and values[i] is not None:
            node.right = TreeNode(values[i])
            waiting.append(node.right)
        i += 1
    return link_parents(root)


def to_list(root: TreeNode | None) -> list:
    """The tree -> its level-order list with None for missing children, trailing Nones cut.

    The opposite of build(): to_list(build(xs)) == xs when xs has no trailing None. (Ready.)
    """
    out, waiting = [], deque([root])
    while waiting:
        node = waiting.popleft()
        if node is None:
            out.append(None)
            continue
        out.append(node.val)
        waiting.append(node.left)
        waiting.append(node.right)
    while out and out[-1] is None:
        out.pop()
    return out


def find(root: TreeNode | None, val) -> TreeNode | None:
    """The first node holding `val` (preorder), or None. A loop with a stack. (Ready.)"""
    stack = [root]
    while stack:
        node = stack.pop()
        if node is None:
            continue
        if node.val == val:
            return node
        stack.append(node.right)
        stack.append(node.left)
    return None


def same_tree(a: TreeNode | None, b: TreeNode | None) -> bool:
    """True if the two trees have the same shape and the same values in the same places."""
    stack = [(a, b)]
    while stack:
        x, y = stack.pop()
        if x is None or y is None:
            if x is not y:  # one is missing and the other is not: different shapes
                return False
            continue
        if x.val != y.val:
            return False
        stack.append((x.left, y.left))
        stack.append((x.right, y.right))
    return True


# --- 1. The lowest common ancestor in any binary tree --------------------------------------------


def lca(root: TreeNode | None, p: TreeNode, q: TreeNode) -> TreeNode | None:
    """The lowest common ancestor of the nodes p and q, which are BOTH in the tree.

    One walk, by recursion. Each call answers: "what do I find below this node?"
      - None              if neither p nor q is below it,
      - p or q            if exactly one of them is below it (or the node IS one of them),
      - the answer        if p and q are in different subtrees of the node: then the node
                          itself is the lowest common ancestor.
    Example on the tree of build(): lca(5, 1) is 3 (5 is on the left of 3, 1 on the right);
    lca(5, 4) is 5 (4 is below 5, and a node is its own ancestor).
    Time O(n): every node is visited at most once. Memory O(h) for the calls that wait.
    """
    # YOUR CODE (gap 1, about 6 lines):
    #   1. If root is None, or root is p, or root is q: return root (nothing below matters).
    #   2. Ask the left subtree, then the right subtree (two recursive calls).
    #   3. If both answers are not None, p and q are on different sides: return root.
    #   4. Otherwise return the answer that is not None (or None if both are None).
    #   Compare nodes with "is", not values: two nodes may hold the same value.
    return None


def lca_with_parents(p: TreeNode, q: TreeNode) -> TreeNode | None:
    """The lowest common ancestor when every node has a parent pointer (no root needed).

    Climb from p to the root and put every node on the way into a set. Then climb from q:
    the first node that is in the set is the answer. Example: from 7 the set is {7, 2, 5, 3};
    climbing from 4: 4 is not in it, 2 is, so the answer is 2.
    Time O(h): two climbs. Memory O(h): the set. Returns None if p and q share no ancestor
    (they are in two different trees).
    """
    # YOUR CODE (gap 2, about 7 lines):
    #   1. seen = set(); while p is not None: add p to seen and move p to p.parent.
    #   2. while q is not None: if q is in seen, return q; otherwise move q to q.parent.
    #   3. After the loop: return None (no common ancestor).
    return None


def lca_two_pointers(p: TreeNode, q: TreeNode) -> TreeNode | None:
    """The same with O(1) memory: two pointers that swap starts. (Ready.)

    Read the parent pointers as two linked lists, p -> ... -> root and q -> ... -> root, that
    merge at the common ancestor and share the rest. Pointer a walks from p; when it falls off
    the root (None) it starts again at q. Pointer b walks from q and restarts at p. Both walk
    the same total distance, (p's path) + (q's path), so they arrive at the meeting node in the
    same step. Example: p = 6 (path 6, 5, 3), q = 4 (path 4, 2, 5, 3):
        a: 6 5 3 None 4 2 [5]     b: 4 2 5 3 None 6 [5]   -> they meet at 5.
    If p and q are in different trees, both reach None in the same step, and None comes back.
    This is the classic "intersection of two linked lists" puzzle.
    Time O(h), memory O(1).
    """
    a, b = p, q
    while a is not b:
        a = a.parent if a is not None else q
        b = b.parent if b is not None else p
    return a


def lca_maybe_missing(root: TreeNode | None, p: TreeNode, q: TreeNode) -> TreeNode | None:
    """The lowest common ancestor, or None if p or q is NOT in the tree. (Ready.)

    lca() stops as soon as it meets p, without looking below it. So if q is missing, lca()
    still returns p, which is wrong. This version visits EVERY node, counts how many of p and
    q it really met, and answers only if it met both (one, if p is q).
    A loop with a stack of our own instead of recursion (postorder: children before the
    node), so it also works on very deep trees. Time O(n), memory O(n) for the answers below.
    """
    if root is None:
        return None
    needed = 1 if p is q else 2
    found = 0
    below = {}  # node -> what was found in its subtree (None, p, q or the answer)
    stack = [(root, False)]  # (node, children already done?)
    while stack:
        node, children_done = stack.pop()
        if not children_done:
            stack.append((node, True))  # come back to it after its children
            for child in (node.right, node.left):
                if child is not None:
                    stack.append((child, False))
            continue
        left = below.pop(node.left, None) if node.left is not None else None
        right = below.pop(node.right, None) if node.right is not None else None
        if node is p or node is q:
            found += 1
            below[node] = node
        elif left is not None and right is not None:
            below[node] = node
        else:
            below[node] = left if left is not None else right
    return below[root] if found == needed else None


# --- 2. The lowest common ancestor in a binary search tree ---------------------------------------


def lca_bst(root: TreeNode | None, p: TreeNode, q: TreeNode) -> TreeNode | None:
    """The lowest common ancestor in a binary search tree, by walking down once.

    At every node, all smaller values are on the left and all bigger ones on the right. So:
      - both values smaller than the node: the answer is in the left subtree, go left;
      - both values bigger: go right;
      - otherwise the node is between them (or equal to one of them): it is the answer.
    Example on build([6, 2, 8, 0, 4, 7, 9, None, None, 3, 5]): lca_bst(3, 5) walks 6 (both
    smaller, go left), 2 (both bigger, go right), 4 (between): the answer is 4.
    Time O(h): one step down per level. Memory O(1). Values are assumed to be all different.
    """
    # YOUR CODE (gap 3, about 8 lines), as a LOOP, not a recursion (a test uses a tree 5,000
    #   levels deep, more than Python's 1,000 nested calls):
    #   1. small, big = the smaller and the bigger of p.val and q.val
    #   2. node = root; while node is not None:
    #        if big < node.val: go left;  elif small > node.val: go right;  else: return node
    #   3. After the loop: return None (only if the values are not in the tree).
    return None


# --- 3. A tree as one line of text, and back ------------------------------------------------------

NULL = "#"  # the null marker: written where a child is missing
SEP = ","  # the separator between two tokens


def serialize(root: TreeNode | None) -> str:
    """The tree -> one line of text: preorder, "#" for every missing child, commas between.

    build([1, 2, 3, None, None, 4, 5]) is 1 with children 2 and 3, and 3 with children 4 and 5:
        "1,2,#,#,3,4,#,#,5,#,#"
    Read it: 1; its left subtree is 2 with two missing children; its right subtree is 3, whose
    left subtree is 4 with two missing children, and whose right subtree is 5 with two missing
    children. A tree of n nodes always has n + 1 missing children: 5 nodes, 6 markers.
    The empty tree is "#". Values are written with str(). Time O(n), memory O(n) for the text.
    """
    tokens = []

    def walk(node):
        """Append the tokens of the subtree under `node` to `tokens`, in preorder."""
        # YOUR CODE (gap 4, about 5 lines):
        #   if node is None: append NULL and return.
        #   Otherwise append str(node.val), then walk the left child, then walk the right child.

    walk(root)
    return SEP.join(tokens)


def deserialize(text: str) -> TreeNode | None:
    """The opposite of serialize(): "1,2,#,#,3,4,#,#,5,#,#" -> the same tree. Values are ints.

    The trick: read the tokens in the SAME order they were written, with one iterator shared by
    all calls. Each call takes the next token: "#" means "no node here"; anything else is a
    node, and the tokens right after it are its whole left subtree, then its whole right one.
    The markers tell each call where its subtree ends, so no other information is needed.
    Time O(n), memory O(n). (Parent pointers are not set here: call link_parents() if needed.)
    """

    def build_next(tokens):
        """Read the subtree that starts at the next token of `tokens`; return its root (or None).

        `tokens` is ONE iterator shared by all the calls: a token taken by one call is gone for
        the others, so each call goes on exactly where the previous one stopped.
        """
        # YOUR CODE (gap 5, about 6 lines):
        #   token = next(tokens); if it is NULL, return None.
        #   Otherwise make node = TreeNode(int(token)), then node.left = build_next(tokens),
        #   then node.right = build_next(tokens), and return node.

    return build_next(iter(text.split(SEP)))  # iter(): next() gives one token after another


def serialize_iterative(root: TreeNode | None) -> str:
    """The same text as serialize(), with a stack of our own instead of recursion. (Ready.)

    Recursion keeps one waiting call per level, and Python allows 1,000 by default: a tree
    1,000 levels deep raises RecursionError. A list used as a stack has no such limit.
    Push the right child BEFORE the left one, so that the left one comes off first (preorder).
    """
    tokens, stack = [], [root]
    while stack:
        node = stack.pop()
        if node is None:
            tokens.append(NULL)
            continue
        tokens.append(str(node.val))
        stack.append(node.right)
        stack.append(node.left)
    return SEP.join(tokens)


def deserialize_iterative(text: str) -> TreeNode | None:
    """The opposite of serialize_iterative(), without recursion, and with checks. (Ready.)

    The stack holds the nodes that still wait for a child, with which child comes next. Each
    token fills the first free place: the left child of the node on top, or else its right
    child; a node whose right place is filled leaves the stack. A new node goes on top, because
    preorder writes its subtree next. Raises ValueError if the text is too short or too long.
    """
    tokens = text.split(SEP)
    if not tokens or tokens[0] == NULL:
        if tokens != [NULL]:
            raise ValueError(f"an empty tree is written {NULL!r}, got {text!r}")
        return None
    root = TreeNode(int(tokens[0]))
    stack = [[root, "left"]]  # [node, which of its children the next token is]
    for i, token in enumerate(tokens[1:], start=1):
        if not stack:
            raise ValueError(f"{len(tokens) - i} token(s) left over after the tree ended")
        parent, side = stack[-1]
        node = None if token == NULL else TreeNode(int(token))
        if side == "left":
            parent.left = node
            stack[-1][1] = "right"
        else:
            parent.right = node
            stack.pop()  # both children placed: this node is finished
        if node is not None:
            node.parent = parent
            stack.append([node, "left"])
    if stack:
        raise ValueError("the text ended before the tree did (missing markers?)")
    return root


def serialize_level(root: TreeNode | None) -> str:
    """Level by level, "#" for a missing child, trailing markers cut. (Ready.)

    LeetCode's way of writing trees: build([1, 2, 3, None, None, 4, 5]) -> "1,2,3,#,#,4,5".
    The empty tree is "" (an empty text).
    """
    return SEP.join(NULL if v is None else str(v) for v in to_list(root))


def deserialize_level(text: str) -> TreeNode | None:
    """The opposite of serialize_level(). Values are ints. (Ready.)"""
    if not text:
        return None
    return build([None if t == NULL else int(t) for t in text.split(SEP)])


def preorder_without_markers(root: TreeNode | None) -> str:
    """Only the values, in preorder: the form that LOSES the shape. (Ready.)

    build([1, 2]) (2 on the left) and build([1, None, 2]) (2 on the right) both give "1,2":
    from "1,2" nobody can tell which tree it was. The null markers are what tells them apart.
    """
    return SEP.join(t for t in serialize_iterative(root).split(SEP) if t != NULL)


def serialize_text(root: TreeNode | None) -> str:
    """Preorder for values that are ANY text, even with commas or "#" inside. (Ready.)

    A comma inside a value, such as the category "home, garden", would cut it in two with the
    plain format. Here each value is written with its length first: "12:home, garden". The
    reader reads the digits up to ":", then exactly that many characters, so nothing inside a
    value is ever taken for a separator. "#" is still the null marker: a value token always
    starts with a digit, so the two never mix. No separator between tokens is needed at all.
    Example: a root "a,b" with a left child "#" -> "3:a,b1:####".
    """
    out, stack = [], [root]
    while stack:
        node = stack.pop()
        if node is None:
            out.append(NULL)
            continue
        value = str(node.val)
        out.append(f"{len(value)}:{value}")
        stack.append(node.right)
        stack.append(node.left)
    return "".join(out)


def deserialize_text(text: str) -> TreeNode | None:
    """The opposite of serialize_text(). Values come back as texts. (Ready.)"""
    pos = 0  # where the next token starts in `text`

    def next_token():
        """Read one token at `pos`: None for "#", else the value text. Moves `pos` on."""
        nonlocal pos
        if text[pos] == NULL:
            pos += 1
            return None
        colon = text.index(":", pos)  # the digits before ':' are the length
        length = int(text[pos:colon])
        value = text[colon + 1 : colon + 1 + length]
        pos = colon + 1 + length
        return value

    value = next_token()
    root = None if value is None else TreeNode(value)
    stack = [[root, "left"]] if root is not None else []
    while stack:  # the same placing as deserialize_iterative()
        parent, side = stack[-1]
        value = next_token()
        node = None if value is None else TreeNode(value)
        if side == "left":
            parent.left = node
            stack[-1][1] = "right"
        else:
            parent.right = node
            stack.pop()
        if node is not None:
            node.parent = parent
            stack.append([node, "left"])
    if pos != len(text):
        raise ValueError(f"{len(text) - pos} character(s) left over after the tree ended")
    return root


def bst_from_preorder(values: list) -> TreeNode | None:
    """A binary search tree from its preorder values alone, without null markers. (Ready.)

    In a search tree the order of the values fixes the shape: the first value is the root,
    the smaller values that follow form its left subtree, the bigger ones its right subtree.
    One pass with a stack of the nodes on the current path down: a new value goes to the
    left of the top if it is smaller; if it is bigger, pop every node smaller than it, and it
    becomes the right child of the last one popped. Each node is pushed and popped once: O(n).
    Example: [6, 2, 0, 4, 3, 5, 8, 7, 9] -> the tree build([6, 2, 8, 0, 4, 7, 9, None, None, 3, 5]).
    """
    if not values:
        return None
    root = TreeNode(values[0])
    stack = [root]
    for value in values[1:]:
        node = TreeNode(value)
        if value < stack[-1].val:
            stack[-1].left = node
        else:
            last = None
            while stack and stack[-1].val < value:
                last = stack.pop()
            last.right = node
        stack.append(node)
    return link_parents(root)


# --- 4. Orbit: the made-up category tree ----------------------------------------------------------

CATEGORY_SQL = (
    Path(__file__).resolve().parents[2]
    / "sql"
    / "017-ctes-subqueries-and-views"
    / "category_tree.sql"
)
# One row of the INSERT in category_tree.sql: ('child', 'parent') or ('all', NULL).
PAIR = re.compile(r"^\s*\('([a-z0-9_]+)', (?:NULL|'([a-z0-9_]+)')\)[,;]")


def read_category_tree(path: Path = CATEGORY_SQL) -> dict:
    """Read the made-up category tree from its SQL file: {category: parent}, root -> None.

    No database is needed: the file is read as text, one ('child', 'parent') pair per line.
    The tree is not binary (a department holds up to 7 groups), but parent pointers work the
    same way for any number of children. (Ready.)
    """
    parents = {}
    for line in path.read_text().splitlines():
        match = PAIR.match(line)
        if match:
            child, parent = match.groups()
            parents[child] = parent
    return parents


def lca_categories(parents: dict, a: str, b: str) -> str | None:
    """The nearest category that holds both a and b: the idea of gap 2, on names. (Ready.)"""
    seen = set()
    while a is not None:
        seen.add(a)
        a = parents[a]
    while b is not None:
        if b in seen:
            return b
        b = parents[b]
    return None


def category_tree_to_text(parents: dict) -> str:
    """The whole category tree as one line: preorder, each name with its number of children.

    A tree with any number of children has no "left" and "right" to mark as missing, so each
    node writes how many children follow instead: "all:6,business:3,auto:0,...". Children are
    sorted by name, so the same tree always gives the same text. (Ready.)
    """
    children, root = {}, None
    for child, parent in parents.items():
        if parent is None:
            root = child
        else:
            children.setdefault(parent, []).append(child)
    tokens, stack = [], [root]
    while stack:
        name = stack.pop()
        kids = sorted(children.get(name, []))
        tokens.append(f"{name}:{len(kids)}")
        stack.extend(reversed(kids))  # the first child by name comes off the stack first
    return ",".join(tokens)


def category_tree_from_text(text: str) -> dict:
    """The opposite of category_tree_to_text(): the line -> {category: parent}. (Ready.)

    The stack holds [name, children still to read] for the nodes on the current path down.
    Before placing a token, finished nodes (0 children left) leave the stack; the node on top
    is then the parent of the token.
    """
    parents, stack = {}, []
    for token in text.split(","):
        name, count = token.rsplit(":", 1)
        while stack and stack[-1][1] == 0:
            stack.pop()
        if stack:
            parents[name] = stack[-1][0]
            stack[-1][1] -= 1
        else:
            parents[name] = None
        stack.append([name, int(count)])
    return parents


# --- 5. main --------------------------------------------------------------------------------------


def main() -> None:
    """Print the answers on the small trees of the page and on the category tree."""
    root = build([3, 5, 1, 6, 2, 0, 8, None, None, 7, 4])
    n = {v: find(root, v) for v in [3, 5, 1, 6, 2, 0, 8, 7, 4]}
    print("tree [3, 5, 1, 6, 2, 0, 8, None, None, 7, 4]")
    for a, b in [(5, 1), (5, 4), (6, 4), (7, 8)]:
        answers = [
            lca(root, n[a], n[b]),
            lca_with_parents(n[a], n[b]),
            lca_two_pointers(n[a], n[b]),
        ]
        print(f"  lowest common ancestor of {a} and {b}: {[x and x.val for x in answers]}")
    stranger = TreeNode(5)  # holds the value 5, but is not a node of the tree
    print(
        f"  with a node that is not in the tree: lca() says {lca(root, n[6], stranger)}, ", end=""
    )
    print(f"lca_maybe_missing() says {lca_maybe_missing(root, n[6], stranger)}")

    bst = build([6, 2, 8, 0, 4, 7, 9, None, None, 3, 5])
    for a, b in [(2, 8), (2, 4), (3, 5)]:
        answer = lca_bst(bst, find(bst, a), find(bst, b))
        print(f"  search tree: lowest common ancestor of {a} and {b}: {answer and answer.val}")

    small = build([1, 2, 3, None, None, 4, 5])
    print("tree [1, 2, 3, None, None, 4, 5] as text")
    print(f"  preorder with markers: {serialize(small)!r}")
    print(f"  level order:           {serialize_level(small)!r}")
    back = deserialize(serialize(small))
    print(f"  read back, the same tree: {same_tree(back, small)}")
    left, right = build([1, 2]), build([1, None, 2])
    print(
        f"  2 on the left / on the right, without markers: {preorder_without_markers(left)!r} / "
        f"{preorder_without_markers(right)!r}; with markers: {serialize(left)!r} / "
        f"{serialize(right)!r}"
    )
    named = TreeNode("home, garden", TreeNode("#1 sellers"), TreeNode("toys"))
    text = serialize_text(named)
    print(f"  values with ',' and '#' inside: {text!r} -> ", end="")
    print(f"same tree: {same_tree(deserialize_text(text), named)}")
    print(f"  a search tree from preorder alone: {to_list(bst_from_preorder([6, 2, 0, 4, 3, 5]))}")

    parents = read_category_tree()
    print(f"the made-up category tree: {len(parents)} categories")
    for a, b in [
        ("small_appliances", "housewares"),
        ("small_appliances", "furniture_decor"),
        ("small_appliances", "auto"),
        ("kitchen", "small_appliances"),
    ]:
        print(f"  nearest category holding {a} and {b}: {lca_categories(parents, a, b)}")
    line = category_tree_to_text(parents)
    print(f"  as one line: {len(line):,} characters, starting {line[:44]!r}...")
    print(f"  read back, the same tree: {category_tree_from_text(line) == parents}")


if __name__ == "__main__":
    main()
