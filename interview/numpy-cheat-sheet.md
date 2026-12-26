# NumPy cheat sheet: idioms and shape rules

From iteration 058, *Review: numbers and gradients*. One page to read in the five minutes before an ML coding round (an interview where you write math code, usually in NumPy, while an engineer watches). Every line was taught in phase 05; the iteration is named in brackets. The last part is yours: add the traps you fell into yourself.

**Words:** an **array** is NumPy's table of numbers; its **shape** says how many numbers in each direction, (n, d) is n rows of d numbers; an **axis** is one direction, axis 0 down the rows, axis 1 across the columns; a **view** shares memory with another array, a **copy** has its own.

## Shapes

| Rule | Example |
|---|---|
| Matrix product: (n × m) · (m × p) = (n × p); the inner sizes must match ('Matrices: tables that transform') | `(2, 3) @ (3, 4)` → `(2, 4)`; `(m, d) @ (d, n)` → `(m, n)` |
| `@` is the matrix product, `*` is number by number | `a * b` needs broadcastable shapes, `a @ b` needs matching inner sizes |
| A 1-D array (shape `(d,)`) is neither a row nor a column | `M @ v` uses it as a column, `v @ M` as a row, `v @ v` is the dot product |
| Make a column or a row on purpose | `v[:, None]` → (d, 1); `v[None, :]` → (1, d) |
| Write the shape beside every line, and assert it | `scores = q @ t.T  # (m, d) @ (d, n) -> (m, n)`; `assert scores.shape == (m, n)` |
| Test with sizes that are all different | 2, 3, 4: a square or equal size hides a wrong axis or a missing transpose |

## Broadcasting, in three steps ('Broadcasting: math without loops')

1. Line the shapes up from the right. 2. Pad the shorter one with 1s on the left. 3. In each place the sizes must be equal or one of them 1; the result takes the bigger one.

| Shapes | Result |
|---|---|
| (n, 1) and (1, m) | (n, m): every pair |
| (n, d) and (d,) | (n, d): the row is used for every row |
| (n, 1, d) and (1, m, d) | (n, m, d): every row minus every row |
| (3,) and (3, 1) | (3, 3), **no error**: the silent bug of predictions as a column |
| (n, d) and (n,) | an error, unless n == d: then **no error and wrong numbers** |

## Axis and keepdims

- `X.sum(axis=0)`: down each column, one number per column, shape (d,). `X.sum(axis=1)`: across each row, one per row, shape (n,). The axis you name disappears.
- `keepdims=True` keeps it as a size of 1: `X.sum(axis=1, keepdims=True)` is (n, 1), a column that broadcasts back onto (n, d). Write it every time you divide or subtract a per-row number.

## Idioms

| Task | One line (or two) |
|---|---|
| Center the columns | `X - X.mean(axis=0, keepdims=True)` |
| Each row divided by its own total, empty rows 0 | `t = X.sum(axis=1, keepdims=True)`; `X / np.where(t == 0, 1, t)` |
| Rows of length 1, zero rows left alone | `n = np.linalg.norm(X, axis=1, keepdims=True)`; `X / np.where(n == 0, 1, n)` |
| Every cosine, m queries against n rows | `unit(Q) @ unit(T).T` → (m, n) |
| Every squared distance, small inputs | `((A[:, None, :] - B[None, :, :]) ** 2).sum(axis=2)` → (n, m), with an (n, m, d) array in between |
| Every squared distance, big inputs | `np.maximum((A*A).sum(1)[:, None] + (B*B).sum(1)[None, :] - 2 * A @ B.T, 0)`; float64; diagonal set to 0 when A is B |
| Top k of one score list, best first | `np.argsort(-s, kind="stable")[:k]` (n log n), or `p = np.argpartition(-s, k - 1)[:k]` then `p[np.argsort(-s[p], kind="stable")]` (about n) |
| Top k per row of a score table | `np.argsort(-S, axis=1, kind="stable")[:, :k]`; argpartition works with `axis=1` too, but keeps ties at the edge in no order |
| Running total | `np.cumsum(x)`; a stretch sum is then one subtraction ('Drill: running totals') |
| Turn a picture | `np.rot90(a, k=-1)` is a clockwise **view**; `.copy()` for a real new array ('Drill: tables in place') |
| Random numbers you can repeat | `rng = np.random.default_rng(seed)`, one generator per job ('Randomness you can repeat') |
| Equal up to rounding | `np.allclose(a, b)`, never `==` on decimals |

## Views and copies ('Broadcasting: math without loops')

- **Views:** slices `a[:2]`, `a[:, 0]`, `a.T`, most `reshape`, `np.broadcast_to`, `np.rot90`.
- **Copies:** `a[[0, 1]]`, `a[a > 0]`, every arithmetic result `a - 1`, `.copy()`, `np.array(a)`.
- `x -= ...` and `x /= ...` write into x; on a view (or on the caller's array) they change someone else's data. Inside a function, write `x = x - ...`.
- `np.shares_memory(a, b)` tells.

## Numbers that round ('Slopes: the derivative', 'Vectors: lists of numbers with a direction')

- Clip a cosine before `arccos`: `np.clip(c, -1, 1)`. Clip a squared distance at 0 before the root.
- `np.where(cond, a / b, 0)` still computes `a / b` everywhere (Python works out both answers first), so 0 / 0 warns: replace the 0 in b first. `np.divide(a, b, out=np.zeros(a.shape), where=b != 0)` works too; without `out=` the skipped places hold garbage.
- Slopes by nudging: central difference, h = 1e-5, in float64. A gradient formula is right when the relative error against nudging is at most 1e-6.
- Sample variance: `np.var(x, ddof=1)`; NumPy's default `ddof=0` divides by n, pandas' `.std()` by n − 1.

## Gradient descent from a blank file ('Gradient descent by hand')

```python
def gradient_descent(gradient, start, lr=0.1, tol=1e-6, max_steps=10_000):
    x = np.array(start, dtype=float)  # our own copy, in decimals
    for step in range(max_steps):  # never loop for ever
        g = gradient(x)  # the slopes here; they point uphill
        if np.linalg.norm(g) <= tol:  # flat enough: the bottom
            return x, step, "converged"
        x = x - lr * g  # one step downhill; a new array
    return x, max_steps, "max_steps"  # say so: it is not convergence
```

Add a check for a walk that flies away (the gradient not finite, or far bigger than at the start). If one step multiplies the distance to the bottom by (1 − c × η), the walk zig-zags above η = 1 ÷ c and flies away above η = 2 ÷ c. Check the gradient by nudging before the first walk, and test on a function whose bottom you worked out by hand.

## What things cost

| Work | Time | Memory |
|---|---|---|
| (n × m) · (m × p) | n × m × p multiplications; O(n³) for square | n × p |
| A score per row, n rows of d numbers | O(n × d) | n |
| Full sort / partition of n numbers | O(n log n) / about n | n |
| Every pair of n and m points of d numbers | O(n × m × d) | n × m for the answer, n × m × d for the broadcast way |
| A Python loop over n numbers | n times the interpreter's bookkeeping, tens of nanoseconds each | |

## My own traps

_Add one line every time a round or a gym task catches you: the trap, how you noticed it, the line that fixes it._

- _..._
