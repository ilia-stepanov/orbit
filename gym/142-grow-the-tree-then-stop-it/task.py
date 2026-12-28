"""Your task for 'Grow the tree, then stop it': grow a whole decision tree by recursion, put the
brakes on, predict with it, and find the weakest link to prune.

Fill in the four places marked "# YOUR CODE". Each needs one to three lines. Then run, from
the project folder (~/orbit):

    uv run pytest gym/142-grow-the-tree-then-stop-it

The tests say which function is still wrong. When all of them pass, run your tree on the
page's eight orders and on the shop (about a minute; the shop part needs the database and is
skipped without it):

    uv run python gym/142-grow-the-tree-then-stop-it/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version, with arrays instead of node objects, a tree for numbers, the full pruning and a text
drawing, is in src/scratch/tree/tree.py.

What this file does:
    1. Node is one place in the tree: what it predicts, how many rows reached it, how mixed
       they are, and, if it asks a question, the question and its two children.
    2. should_stop() is the brakes: the rules that make a node a leaf.         (gap 1)
    3. grow() makes a node, asks best_split() (the earlier page's module) for its question,
       and calls itself on the rows of each side: recursion.                   (gap 2)
    4. predict_proba_one() walks one order from the root down to its leaf.     (gap 3)
    5. link_strength() says how much impurity each leaf of a branch buys: the alpha at which
       cost-complexity pruning cuts the branch                                 (gap 4);
       weakest_link() and pruning_alphas() use it to list the alphas where cuts happen (given).
    6. main() runs everything on the eight orders and on the shop (given).

Words used below:
    node, root, leaf  a place in the tree; the root sees all the rows; a leaf asks nothing and
                      predicts the share of late orders among its training rows
    depth             the number of questions from the root to a node (the root has depth 0)
    recursion         a function that calls itself on a smaller input, here on the rows of one
                      side; the BASE CASE, where it stops, is a leaf
    brake             a stopping rule: max_depth (deepest leaf), min_samples_split (fewest
                      rows a node needs to ask a question), min_samples_leaf (fewest rows a side
                      may keep)
    impurity          how mixed a group is; here the Gini impurity 1 - sum of p^2
    Split             the result of best_split(): column, threshold, gain, and goes_left(X),
                      which answers the question for every row (True = left)
    R(t)              the cost of node t as a leaf: n_t / n_total x impurity(t)
    branch            a node and everything below it
    alpha             the price of one leaf: cost = sum of R over the leaves + alpha x leaves
"""

from dataclasses import dataclass

import numpy as np

from scratch.tree.split import Split, best_split, gini


@dataclass
class Node:
    """One node. A leaf has split = None and no children."""

    late_share: float  # the share of late orders among the training rows of this node
    n: int  # how many training rows reached it
    impurity: float  # their Gini impurity
    depth: int  # questions above it (root = 0)
    split: Split | None = None  # its question, if it asks one
    left: "Node | None" = None  # the "yes" side (value <= threshold)
    right: "Node | None" = None  # the "no" side


@dataclass(frozen=True)
class Brakes:
    """The stopping rules, with scikit-learn's names; None = no limit on the depth."""

    max_depth: int | None = None
    min_samples_split: int = 2
    min_samples_leaf: int = 1


def should_stop(n: int, depth: int, impurity: float, brakes: Brakes) -> bool:
    """True when the node must stay a leaf, before any question is looked for.

    In:  n, the rows that reached the node; depth, its depth; impurity, their Gini; brakes.
    Out: True if any of these holds:
         - there is a max_depth and the node is already at it (depth >= max_depth);
         - the node has fewer than min_samples_split rows;
         - the node has fewer than 2 x min_samples_leaf rows (no question could leave enough
           rows on both sides);
         - the node is pure (impurity 0: all rows on time, or all late).
    Example: n = 40, depth = 2, impurity 0.3, Brakes(max_depth=2) -> True (the depth brake).
    """
    # YOUR CODE (gap 1): one boolean expression joining the four rules with "or".
    # Three lines at most, replacing the one below.
    return False


def grow(X: np.ndarray, y: np.ndarray, brakes: Brakes, depth: int = 0) -> Node:
    """Grow the tree (or the branch) for these rows, by recursion.

    In:  X, one row per order and one column per input (NaN allowed); y, 0/1 labels;
         brakes; depth of the node being made.
    Out: the Node, with its whole branch below it.
    """
    counts = np.bincount(y, minlength=2)  # [on time, late]
    node = Node(late_share=counts[1] / len(y), n=len(y), impurity=gini(counts), depth=depth)
    if should_stop(len(y), depth, node.impurity, brakes):
        return node  # a base case: a leaf
    split = best_split(X, y, "gini", brakes.min_samples_leaf)
    if split is None:  # no question possible (all values equal, or sides too small)
        return node
    node.split = split
    # YOUR CODE (gap 2): send the rows to their sides with split.goes_left(X) (True = left),
    # then make node.left from the rows that go left and node.right from the others, each by
    # calling grow() again one level deeper. Three lines, replacing the line below (which
    # leaves the node a leaf).
    node.split = None
    return node


def predict_proba_one(root: Node, row: np.ndarray) -> float:
    """The probability of late for one order: the late share of the leaf it ends in.

    In:  the root of a grown tree; row, the inputs of one order (a 1-D array).
    Out: a number from 0 to 1.
    How: start at the root; while the node asks a question, answer it for this row and go
    to the left or right child; at a leaf, return its late_share.
    Example: on the page's eight orders, a new order at 300 km answers "distance <= 315?"
    with yes and lands in the leaf of the three near orders: 0.0.
    """
    node = root
    # YOUR CODE (gap 3): the walk. split.goes_left() wants a table, so give it row[None, :]
    # (the row as a table of one row) and take [0] of the answer. Three lines.
    return node.late_share


def predict_proba(root: Node, X: np.ndarray) -> np.ndarray:
    """predict_proba_one() for every row (given)."""
    return np.array([predict_proba_one(root, row) for row in np.asarray(X, dtype=float)])


def leaves(node: Node) -> list[Node]:
    """Every leaf of the branch of node, from left to right (given; recursion again)."""
    if node.split is None:
        return [node]
    return leaves(node.left) + leaves(node.right)


def link_strength(node: Node, n_total: int) -> float:
    """g(t): the impurity each leaf of the branch of node buys, per leaf it adds.

    In:  a node that asks a question; n_total, the training rows of the whole tree.
    Out: g(t) = (R(t) - R(branch)) / (leaves of the branch - 1), with
         R(t) = node.n / n_total x node.impurity (the cost if the node were a leaf) and
         R(branch) = the sum of R over the leaves of its branch.
    Example: on the page's eight orders, the node "distance <= 610?" has 4 rows, 3 of them
    late (Gini 0.375), so R(t) = 4/8 x 0.375 = 0.1875; its branch ends in 3 pure leaves
    (R 0 each), so g = (0.1875 - 0) / (3 - 1) = 0.09375: the first weakest link.
    """
    branch_leaves = leaves(node)
    r_branch = sum(leaf.n / n_total * leaf.impurity for leaf in branch_leaves)
    # YOUR CODE (gap 4): R(t) of the node itself, then g(t). Two lines, replacing the two below.
    r_node = r_branch
    return 0.0 * r_node


def inner_nodes(node: Node) -> list[Node]:
    """Every node of the branch that asks a question, root first (given)."""
    if node.split is None:
        return []
    return [node, *inner_nodes(node.left), *inner_nodes(node.right)]


def weakest_link(root: Node, n_total: int) -> tuple[Node, float]:
    """The question whose branch buys the least impurity per leaf, and its g (given).

    Ties: the first in the order root, left branch, right branch (as scikit-learn).
    """
    best, best_g = None, np.inf
    for node in inner_nodes(root):
        g = link_strength(node, n_total)
        if g < best_g:
            best, best_g = node, g
    return best, best_g


def pruning_alphas(root: Node) -> list[float]:
    """The alphas of the cost-complexity path: cut the weakest link until only the root is
    left (given). Warning: this cuts the tree it is given; grow a fresh one to keep it."""
    alphas = [0.0]
    while root.split is not None:
        node, g = weakest_link(root, root.n)
        node.split, node.left, node.right = None, None, None  # the branch becomes one leaf
        alphas.append(float(g))
    return alphas


def depth_of(node: Node) -> int:
    """The depth of the deepest leaf (given)."""
    return max(leaf.depth for leaf in leaves(node))


def main() -> None:
    """Run your tree on the page's eight orders and on the shop (given)."""
    # 1. The page's eight made-up orders, sorted by distance.
    X8 = np.array([[80.0], [150.0], [230.0], [400.0], [520.0], [700.0], [1100.0], [1900.0]])
    y8 = np.array([0, 0, 0, 1, 0, 1, 1, 0])
    tree = grow(X8, y8, Brakes())
    print(
        f"eight orders  {len(leaves(tree))} leaves, depth {depth_of(tree)}, "
        f"300 km -> {predict_proba_one(tree, np.array([300.0])):.2f}; "
        f"pruning alphas {[round(a, 5) for a in pruning_alphas(tree)]}"
    )
    print("              (page: 5 leaves, depth 4, 0.00; [0.0, 0.09375, 0.1125, 0.16875])")

    # 2. The shop: learn on the orders before 1 March 2018, look at March to May.
    import psycopg  # the PostgreSQL driver: imported here to recognize its errors

    from orbit.models.delivery.data import LABEL
    from orbit.models.delivery.features import FEATURES
    from orbit.models.delivery.train import load_examples
    from scratch.metrics.roc import roc_auc_by_ranks

    try:
        orders = load_examples()
    except (psycopg.Error, SystemExit) as error:  # no database, or no .env with the password
        print(f"no database ({type(error).__name__}): the shop part is skipped")
        return
    when = orders["order_purchase_timestamp"]
    fit = orders[when < "2018-03-01"]
    val = orders[(when >= "2018-03-01") & (when < "2018-06-01")]
    X, y = fit[FEATURES].to_numpy(float), fit[LABEL].to_numpy().astype(int)
    Xv, yv = val[FEATURES].to_numpy(float), val[LABEL].to_numpy().astype(int)
    print(f"the shop      {len(y):,} fit orders, {len(yv):,} validation orders (March to May)")
    for brakes in (
        Brakes(max_depth=3),
        Brakes(max_depth=6),
        Brakes(min_samples_leaf=400),
        Brakes(),
    ):
        tree = grow(X, y, brakes)
        fit_auc = roc_auc_by_ranks(y, predict_proba(tree, X))
        val_auc = roc_auc_by_ranks(yv, predict_proba(tree, Xv))
        print(
            f"  {brakes!s:<70} leaves {len(leaves(tree)):>5,}  AUC fit {fit_auc:.4f}  "
            f"validation {val_auc:.4f}"
        )


if __name__ == "__main__":
    main()
