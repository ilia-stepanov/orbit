# 050 · Matrices: tables that transform

`ML` · `Scratch` · [Phase 05: Numbers, vectors and gradients](README.md) · 30 minutes

**Goal:** learn what a matrix is and what it does to a vector, on a real order of the shop and on points of a plane that turn and stretch. Write the matrix product by hand with three loops, count its multiplications, time it against NumPy on this server, and learn to read shapes, because most bugs in machine learning code are tables whose shapes do not fit, or fit by accident.

**You will learn:** what a matrix, its shape and its transpose are; how a matrix turns one vector into another (a **linear transformation**), read in two ways, row by row and column by column; how to multiply two matrices, and why the order matters; the shape rule (n × m) · (m × p) = (n × p), the error NumPy prints when it is broken, and the worse bug when it is not; the identity matrix; what a product costs (n × m × p multiplications) and how that connects to big O; why NumPy's product was 3,318 times faster than our three loops on 200 × 200 matrices (compiled code, the BLAS library, the processor's caches and 64 threads), each reason measured.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **List, loop, function:** a **list** holds values in order, `[2, 2, 1]`; a **for loop** does the same steps for each value; a **function** is a named piece of code that takes inputs and gives back a result ('Drill: count things with Python').
- **Vector, dimension:** a vector is an ordered list of numbers, such as (2, 2, 1); its dimension is how many numbers it has, here 3 ('Vectors: lists of numbers with a direction').
- **Dot product:** multiply two vectors number by number and add the products up: (1, 2) · (5, 6) = 1 × 5 + 2 × 6 = 17 ('Vectors: lists of numbers with a direction').
- **Norm (length) and cosine similarity:** the norm of a vector is its length, √(v · v), so (3, 4) has length 5; the cosine similarity of two vectors says how alike their directions are, from 1 (same direction) to −1 (opposite) ('Vectors: lists of numbers with a direction').
- **NumPy array:** NumPy is the Python library for fast math on lists and tables of numbers; its array keeps the numbers side by side in one block of memory ('Vectors: lists of numbers with a direction').
- **Big O and the exponent k:** big O says how the work grows with the size n of the input (O(n²): twice the input, four times the work); if a time grows like n to the power k, then k = log(t₂ / t₁) / log(n₂ / n₁) from two sizes ('How fast is your code?').
- **Median:** the middle value of several timings after sorting them, so that one slow run does not count much ('How fast is your code?').
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers.

> **From Kenji, head of the machine learning platform:** Last night a new training script crashed with "matmul: Input operand 1 has a mismatch in its core dimension 0", and nobody on call could say what it meant. Worse, last month another script ran without any error and gave wrong totals, because a table was stored the wrong way round. Almost everything our models do is multiplying tables of numbers, so I need you to read shapes before you review anyone's code, and to tell me what one of these multiplications costs when the tables get big.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill four gaps, run your code, run the full measurement | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'How fast is your code?', whose timer and exponent this page uses to time matrix products; two from 'Embeddings: meaning as numbers' and three from 'Search by meaning in NumPy', where a matrix of embeddings already met a vector. Two come from further back: a join that multiplies rows, and the size of the matrices inside our language model. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 050` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **vector** is an ordered list of numbers; **NumPy** is the Python library for fast math on lists and tables of numbers; **big O notation** says how the work of a solution grows with the size n of its input; ms is a millisecond, a thousandth of a second.

**1.** *(review: 'How fast is your code?')* A function took 2 ms for n = 100 and 16 ms for n = 200. If its time grows like n to the power k, what is k? (k = log(t₂ / t₁) / log(n₂ / n₁).)

- A. 1
- B. 1.5
- C. 2
- D. 3

**Your answer:**

**2.** *(review: 'How fast is your code?')* You want to time a call that takes about 0.01 ms. What is the right way?

- A. Time it once with `time.time()`, the clock on the wall
- B. Time it once and multiply by 1,000 to be safe
- C. Time it with `tracemalloc` switched on, so the memory is measured at the same time
- D. Put many calls into one timing (timeit's rule: until one timing lasts at least 0.2 s), divide by the number of calls, and repeat that several times

**Your answer:**

**3.** *(review: 'How fast is your code?')* A function goes through n orders, and for each order through all m products of the catalogue. What is its time complexity?

- A. O(n + m), because there are two loops
- B. O(n × m): a loop inside a loop multiplies
- C. O(n), because only the orders count
- D. O(log n), because the inner loop is short

**Your answer:**

**4.** *(review: 'Embeddings: meaning as numbers')* What is the dot product of (2, −1, 0) and (1, 2, 5), and what does it say about the two vectors?

- A. 2 × 1 + (−1) × 2 + 0 × 5 = 0: their cosine similarity is 0, they stand at a right angle
- B. 7: they point the same way
- C. −1: they point in opposite directions
- D. (2, −2, 0): a dot product is a vector

**Your answer:**

**5.** *(review: 'Embeddings: meaning as numbers')* What is the length (norm) of the vector (2, 3, 6)?

- A. 11, the sum of its numbers
- B. 6, its largest number
- C. 7: √(2² + 3² + 6²) = √(4 + 9 + 36) = √49
- D. 49, the sum of the squares

**Your answer:**

**6.** *(review: 'Search by meaning in NumPy')* `matrix` holds the vectors of an index, one per row. What is `matrix.T`, and does it copy the numbers?

- A. A new array with every number doubled
- B. A sorted copy of the rows
- C. A copy of the matrix with its rows in reverse order
- D. The same numbers read as columns: a **view** (a second name for the same block of memory), so nothing is copied; `np.shares_memory(matrix, matrix.T)` is True

**Your answer:**

**7.** *(review: 'Search by meaning in NumPy')* For a million vectors, a Python loop over the rows with NumPy's dot product inside, `[np.dot(row, query) for row in matrix]`, took 1,319 ms; `matrix @ query` took 76 ms. Why is the loop slower, when each `np.dot` is already fast?

- A. `np.dot` gives less precise numbers
- B. The loop reads the vectors from disk
- C. Each of the million calls still pays Python's bookkeeping once (finding the function, checking types, making a result object); one `matrix @ query` pays it once for all rows
- D. The loop sorts the scores

**Your answer:**

**8.** *(review: 'Search by meaning in NumPy')* The product of a million vectors with the question took 312 ms with one thread and 76 ms with all of them. What does that show?

- A. One thread gives wrong results
- B. **OpenBLAS** (the library of fast linear algebra that NumPy calls) splits the rows over many processor cores, which work at the same time
- C. The second run was faster because the data was cached on disk
- D. Threads make each multiplication more precise

**Your answer:**

**9.** *(review: 'Joins and their traps')* `sellers CROSS JOIN category_translation` gave 219,745 rows from 3,095 sellers and 71 categories. Why so many?

- A. A CROSS JOIN has no condition: every row of one table meets every row of the other, so the rows multiply, 3,095 × 71
- B. The categories were repeated by mistake
- C. A CROSS JOIN copies every table ten times
- D. PostgreSQL added an index

**Your answer:**

**10.** *(review: 'How a language model works')* One feed-forward matrix of Qwen3-8B has 4,096 rows and 12,288 columns. How many numbers does it hold?

- A. 4,096 × 12,288 = about 50.3 million: rows times columns
- B. 4,096 + 12,288 = 16,384
- C. 4,096 × 4,096 = about 16.8 million
- D. 12,288 × 12,288 = about 151 million

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a matrix is, what it does to a vector, how two matrices are multiplied, how to read their shapes, what a product costs, and why NumPy does it thousands of times faster than three Python loops. Every new word is explained the first time it appears.

### 1. A matrix is a table of numbers

A **matrix** is a table of numbers in rows and columns. Its **shape** says how many of each: a matrix of shape 3 × 2 (read "three by two") has 3 rows of 2 numbers. The rows always come first. We write the number in row i and column j as M_ij, counting from 1 on paper and from 0 in Python, where it is `m[i][j]` for a list of rows or `m[i, j]` for a NumPy array. NumPy keeps the shape in `m.shape`, for example `(3, 2)`.

You have met matrices already, perhaps without the name:

- The index of 'Search by meaning in NumPy' was a matrix of shape (19, 1024): 19 handbook pages, one embedding of 1,024 numbers per row.
- Qwen3-8B, our language model, is mostly matrices: each of its 36 layers holds three feed-forward matrices of 4,096 × 12,288 numbers ('How a language model works').
- A table of data for a model, one row per order and one column per **feature** (a measured property, such as the distance or the weight), is a matrix too.

**Our example: a real order of the shop.** Order `168d3552147af1da6282c46975968c45` (housewares, July 2017) bought 2 units of product A, 2 units of product B and 1 unit of product C. Here is what one unit of each costs and weighs, from the tables `order_items` and `products` (practice step 4 checks it in the database):

| One unit of | A (`00ba6d76…`) | B (`ff95ac47…`) | C (`cd489785…`) |
|---|---|---|---|
| price (R$, Brazilian reais) | 47.99 | 71.00 | 70.00 |
| freight (R$) | 14.36 | 13.52 | 6.76 |
| weight (kg) | 7.85 | 5.30 | 5.30 |

That table, without its labels, is a 3 × 3 matrix: one row per total we want (price, freight, weight), one column per product. Call it P, the **per-unit table**. The order itself is a vector of 3 numbers, the **basket** q = (2, 2, 1): how many units of each product.

### 2. A matrix times a vector: one dot product per row

Multiplying a matrix by a vector gives a new vector, with one number per row of the matrix:

> y_i = M_i1 × q_1 + M_i2 × q_2 + ... + M_im × q_m

Read it as: "number i of the result is row i of the matrix dotted with the vector: multiply the first number of the row by the first number of the vector, the second by the second, up to the m-th, and add everything up". Here i is the row, m the number of columns, M_ij the number in row i and column j, and q_j the j-th number of the vector. So an n × m matrix times a vector of m numbers gives a vector of n numbers. In NumPy it is written `M @ q` (`@` is Python's sign for the matrix product).

**Worked example, the order.** P times q = (2, 2, 1):

```
          A      B      C        basket
price  [ 47.99  71.00  70.00 ]   [ 2 ]     2 × 47.99 + 2 × 71.00 + 1 × 70.00 = 307.98
freight[ 14.36  13.52   6.76 ] × [ 2 ]  =  2 × 14.36 + 2 × 13.52 + 1 × 6.76  =  62.52
weight [  7.85   5.30   5.30 ]   [ 1 ]     2 × 7.85  + 2 × 5.30  + 1 × 5.30  =  31.60
```

The order cost R$ 307.98 for the goods and R$ 62.52 for freight, and weighed 31.6 kg. The shop's own table of payments says the customer paid R$ 370.51, which is 307.98 + 62.52 = 370.50 and one cent of rounding. In SQL, `SUM(price)` over the items of an order does the same work: a sum of quantity × price is a dot product.

**The same product, read by columns.** The result is also a mix of the matrix's columns, each weighted by a number of the vector:

> M q = q_1 × (column 1) + q_2 × (column 2) + ... + q_m × (column m)

Read it as: "M times q is q₁ times the first column, plus q₂ times the second column, and so on". For the order: 2 × (47.99, 14.36, 7.85) + 2 × (71.00, 13.52, 5.30) + 1 × (70.00, 6.76, 5.30) = (307.98, 62.52, 31.60), the same three numbers. The basket says how much of each product's column to take. Both readings are worth keeping: rows when you think "one score per row" (the search of 'Search by meaning in NumPy'), columns when you think "a mix of ingredients" (this order).

Our hand-written version is `matvec()` in [`src/scratch/numbers/matrices.py`](../../src/scratch/numbers/matrices.py): one loop over the rows, and inside it one loop that adds up row[j] × v[j]. NumPy already has a fast dot product, and 'Embeddings: meaning as numbers' wrote one in `scratch.search.similarity`; here the inner loop is written out on purpose, so that every multiplication can be seen and counted.

### 3. A matrix transforms: turning and stretching points

A matrix turns every vector into another vector. Such a rule, "vector in, vector out", is called a **transformation**. The ones a matrix makes have two properties, and they are called **linear transformations**:

> M (a + b) = M a + M b        and        M (c × a) = c × (M a)

Read them as: "the result of a sum is the sum of the results" and "a vector made c times longer gives a result c times bigger". Here a and b are vectors and c a number. For the shop: two baskets bought together cost the sum of what each costs, and twice the basket costs twice as much. A fixed delivery fee of R$ 5 per order would break this (twice the basket would not cost twice as much); such a rule is a matrix product plus a fixed vector, M q + b, which is what the **linear layer** y = W x + b of 'Search by meaning in NumPy' computes.

The other direction holds too: every linear transformation of vectors of m numbers into vectors of n numbers is some n × m matrix. To find the matrix, look at where it sends the simple vectors (1, 0, 0, ...), (0, 1, 0, ...), and so on: **those results are the columns of the matrix**. That is the column reading of part 2 again.

**Points of a plane.** Points on a sheet of paper are vectors of 2 numbers, (x, y). Two classic 2 × 2 matrices:

- **Stretch** x by s_x and y by s_y: S = [[s_x, 0], [0, s_y]]. With S = [[2, 0], [0, 1]], the point (1, 1) goes to (2 × 1 + 0 × 1, 0 × 1 + 1 × 1) = (2, 1): twice as wide, as tall as before.
- **Turn** by an angle a around (0, 0), counterclockwise: R = [[cos a, −sin a], [sin a, cos a]]. Here cos and sin are the cosine and sine of the angle from school geometry: cos 90° = 0, sin 90° = 1, cos 30° ≈ 0.866, sin 30° = 0.5. For 90°, R = [[0, −1], [1, 0]]: the point (1, 0) goes to (0 × 1 + (−1) × 0, 1 × 1 + 0 × 0) = (0, 1), a quarter turn. Its columns, (0, 1) and (−1, 0), are where (1, 0) and (0, 1) land. For 30°, (1, 0) goes to (0.866, 0.5).

A unit square (the four corners (0, 0), (1, 0), (1, 1), (0, 1)) under both:

| Corner | Stretched by S = [[2, 0], [0, 1]] | Then turned by R(90°) | Turned first, then stretched |
|---|---|---|---|
| (0, 0) | (0, 0) | (0, 0) | (0, 0) |
| (1, 0) | (2, 0) | (0, 2) | (0, 1) |
| (1, 1) | (2, 1) | (−1, 2) | (−2, 1) |
| (0, 1) | (0, 1) | (−1, 0) | (−2, 0) |

The corner (0, 0) never moves: a linear transformation always keeps the zero vector where it is (M times zeros is zeros). The last two columns differ: stretching and then turning gives a tall rectangle, turning and then stretching a wide one. The order of the steps matters, and part 4 shows that this is the order of the matrices in a product. (The computer gives cos 90° as 6.1 × 10⁻¹⁷ instead of 0, a rounding of the number π; tests compare with a small tolerance for this reason.)

A turn keeps every length (the corner (1, 1) is √2 from (0, 0) before and after); a stretch changes lengths. In machine learning, the matrices are not chosen by hand like these: a model learns them from data, and each layer is a linear transformation of the vector that comes in.

### 4. A matrix times a matrix: every row with every column

Several baskets at once: put each basket in a column of a matrix Q. The real basket (2, 2, 1) and a made-up second one, (1, 0, 3), give Q of shape 3 × 2. Then P times Q is P times each column, side by side:

> C_ij = A_i1 × B_1j + A_i2 × B_2j + ... + A_im × B_mj

Read it as: "the number in row i and column j of the product is row i of A dotted with column j of B". A has shape n × m, B has shape m × p, C has shape n × p, and the sum runs over the m inner positions. In NumPy: `A @ B`.

**Worked example with small numbers.** A = [[1, 2], [3, 4]], B = [[5, 6], [7, 8]]:

```
C_11 = 1 × 5 + 2 × 7 = 19      C_12 = 1 × 6 + 2 × 8 = 22
C_21 = 3 × 5 + 4 × 7 = 43      C_22 = 3 × 6 + 4 × 8 = 50        A @ B = [[19, 22], [43, 50]]
```

For the shop, P (3 × 3) times Q (3 × 2) gives a 3 × 2 table: the totals of each basket in its own column, (307.98, 62.52, 31.60) for the real one and (257.99, 34.64, 23.75) for the made-up one (1 × 47.99 + 0 × 71.00 + 3 × 70.00 = 257.99).

**Written by hand: three loops.** This is `matmul()` in [`src/scratch/numbers/matrices.py`](../../src/scratch/numbers/matrices.py), without the comments and the shape check:

```python
c = [[0.0] * p for _ in range(n)]  # n rows of p zeros
for i in range(n):  # every row of a ...
    for j in range(p):  # ... with every column of b ...
        total = 0.0
        for k in range(m):  # ... multiplied number by number and added up
            total += a[i][k] * b[k][j]
        c[i][j] = total
```

**The order matters: A B is usually not B A.** With the turn R(90°) and the stretch S of part 3: R S means "first S, then R", because in R S q the matrix next to q acts first. (1, 0) goes to (0, 2) under R S and to (0, 1) under S R, the two last columns of the table in part 3. For A = [[1, 2], [3, 4]] and B = [[0, 1], [1, 0]] (a matrix that swaps the two numbers of a vector): A B = [[2, 1], [4, 3]] swaps the columns of A, B A = [[3, 4], [1, 2]] swaps its rows. Multiplying numbers, 3 × 5 = 5 × 3; multiplying matrices, the order is part of the meaning. What does hold is grouping: (A B) C = A (B C), which part 7 turns into a large saving.

**A product of matrices is one transformation.** R S is a single 2 × 2 matrix that stretches and turns in one step. That is how a chain of layers can be thought of: each layer one transformation, the chain their product (with something between them that is not linear, or the whole chain would collapse into one matrix; the later phases on neural networks come back to this).

### 5. Reading shapes: the rule, the error, and the silent bug

**The rule.**

> (n × m) · (m × p) = (n × p)

Read it as: "an n-by-m matrix times an m-by-p matrix gives an n-by-p matrix: the two inner numbers must be equal, and the two outer numbers are the shape of the result". The inner numbers must be equal because each number of the result is the dot product of a row of the left matrix (m numbers) and a column of the right one (m numbers), and a dot product needs two lists of the same length. Examples: (2 × 3) · (3 × 4) = (2 × 4); (3 × 3) · (3 × 2) = (3 × 2), the baskets; (19 × 1024) · (1024) = (19), the search; (1 × 3) · (3 × 1) = (1 × 1), a dot product; (3 × 1) · (1 × 3) = (3 × 3), every number of one vector times every number of the other.

A good habit: **write the shapes next to the code**, `totals = baskets @ per_unit.T  # (2, 3) @ (3, 3) -> (2, 3)`, and check them with `assert totals.shape == (2, 3)`. Reviewers read shapes first.

**The typical bug.** Data usually arrives with **one example per row**: a table of orders has one order per row and one product per column. Our two baskets, stored that way, are a 2 × 3 matrix, `orders_as_rows`. Putting it where the columns were expected:

```
per_unit @ orders_as_rows        # (3, 3) @ (2, 3)
ValueError: matmul: Input operand 1 has a mismatch in its core dimension 0, with gufunc
signature (n?,k),(k,m?)->(n?,m?) (size 2 is different from 3)
```

That is Kenji's error, word by word: **input operand 1** is the second matrix (NumPy counts from 0); its **core dimension 0** is its number of rows; the **gufunc signature** `(n?,k),(k,m?)->(n?,m?)` is the shape rule written in NumPy's shorthand: (n × k) times (k × m) gives (n × m), the same k on both sides (the `?` means that size may be missing, for a vector). "Size 2 is different from 3": the right matrix has 2 rows, and the left one has 3 columns. Our `matmul()` says the same in plain words:

```
ValueError: cannot multiply a 3x3 matrix by a 2x3 matrix: the left one has 3 columns but the right
one has 2 rows. (n x m) times (m x p) gives (n x p): the two inner numbers must be equal. Is one of
them stored the other way round (try a transpose)?
```

The fix is a transpose (part 6): either `per_unit @ orders_as_rows.T`, (3 × 3) · (3 × 2) = (3 × 2), one basket per column, or `orders_as_rows @ per_unit.T`, (2 × 3) · (3 × 3) = (2 × 3), one order per row, which keeps the shape the data came in: [[307.98, 62.52, 31.60], [257.99, 34.64, 23.75]].

**The silent bug.** An error is the lucky case. Here the per-unit table is square, 3 × 3, so `orders_as_rows @ per_unit` (without the transpose) has the shape (2 × 3) · (3 × 3) = (2 × 3), runs without a word, and gives [[132.55, 174.34, 158.82], [71.54, 86.90, 85.90]]: numbers of the right shape and the wrong meaning (it mixes a price, a freight and a weight into each total). That is Kenji's second script. Square matrices, and sizes that happen to be equal (a model with 3 features and a batch of 3 examples), hide shape bugs. Two defenses: check one result by hand, as we did with the order (R$ 307.98 is a fact from the shop), and in tests use sizes that are all different, such as 2, 3 and 4, so that a wrong order fails loudly.

**Vectors in NumPy have no row or column.** A 1-D array of shape (3,) is neither: `M @ v` treats v as a column, `v @ M` as a row, and `v @ v` is the dot product, a single number. A 2-D array of shape (3, 1) is a real column, and (1, 3) a real row. Mixing (3,) with (3, 1) does not raise an error either: NumPy then stretches arrays to fit each other by its rules of **broadcasting**, which 'Broadcasting: math without loops' explains, with its traps.

### 6. The transpose and the identity

**The transpose** of a matrix, written Mᵀ (read "M transposed"), is the same numbers with rows and columns swapped: the number at row i, column j moves to row j, column i. An n × m matrix becomes m × n. Example:

```
[[1, 2, 3],        transposed        [[1, 4],
 [4, 5, 6]]   (2 × 3)    ->    (3 × 2)   [2, 5],
                                         [3, 6]]
```

In NumPy it is `m.T`, and it copies nothing: it is a **view** (a second name for the same numbers, read in another order), as 'Search by meaning in NumPy' showed. Transposing twice gives the matrix back.

**The transpose of a product reverses the order:**

> (A B)ᵀ = Bᵀ Aᵀ

Read it as: "A times B, transposed, equals B transposed times A transposed". The shapes say why it cannot be Aᵀ Bᵀ: with A of shape 2 × 3 and B of shape 3 × 4, A B is 2 × 4 and its transpose 4 × 2; Bᵀ Aᵀ is (4 × 3) · (3 × 2) = (4 × 2), which fits; Aᵀ Bᵀ would be (3 × 2) · (4 × 3), which does not even fit. The fix of part 5 is this rule at work: `orders_as_rows @ per_unit.T` is (per_unit @ orders_as_rows.T)ᵀ, the same totals with orders as rows.

**The identity matrix**, written I (or I_n for size n), is the square matrix with 1 on its **diagonal** (from top left to bottom right) and 0 everywhere else:

```
I_3 = [[1, 0, 0],
       [0, 1, 0],
       [0, 0, 1]]
```

It changes nothing: I v = v for every vector, and A I = I A = A for every matrix of a fitting size, as multiplying a number by 1 changes nothing. Worked example: I_3 times the basket (2, 2, 1) gives (1 × 2 + 0 + 0, 0 + 1 × 2 + 0, 0 + 0 + 1 × 1) = (2, 2, 1). In NumPy: `np.eye(3)`. It is the starting point of many things: a turn by 0° is the identity, and a matrix that undoes another is its **inverse**, the one whose product with it is I (a turn by −90° undoes a turn by 90°, so R(−90°) R(90°) = I; for a turn, the inverse is the transpose).

### 7. What a product costs

**Counting.** Each of the n × p numbers of the product (n × m) · (m × p) is a dot product of m pairs: m multiplications and m − 1 additions. So:

> multiplications = n × m × p        additions = n × p × (m − 1)

Read it as: "n times m times p multiplications, and n times p times m-minus-one additions", about **2 × n × m × p** operations in all. Worked example: (2 × 3) · (3 × 4) has 8 results, each 3 multiplications and 2 additions: 24 multiplications and 16 additions. For two square n × n matrices it is n³ multiplications: a million for n = 100, a billion for n = 1,000. The result needs n × p numbers of memory. `count_operations()` in the finished module computes both counts.

**Big O.** In the words of 'How fast is your code?': three loops one inside another multiply, so the product of two n × n matrices is **O(n³)**, cubic: twice the size, 2³ = 8 times the work; ten times the size, a thousand times. A matrix times a vector is O(n × m), quadratic for a square matrix. Measured on this server with our three loops (practice step 3; medians of three runs of the script):

| n | Multiplications (n³) | Three loops | Ratio to the size before |
|---|---|---|---|
| 50 | 125,000 | 5.65 ms | |
| 100 | 1,000,000 | 50.5 ms | ×8.9 for twice the size |
| 200 | 8,000,000 | 401 ms | ×7.9 for twice the size |

The exponent through the three sizes is **k = 3.08** (the same `fit_power_law()` as 'How fast is your code?'): cubic. The loops did about 40 million operations per second at every size, so one multiply-and-add in Python costs about 25 ns (nanoseconds, billionths of a second). The line predicts 59 seconds for n = 1,000 and 1.2 hours for n = 4,000.

**Shapes decide the cost.** The same 20,000 numbers can cost very different amounts. A 2,000 × 10 matrix times a 10 × 2,000 matrix gives a 2,000 × 2,000 result: 2,000 × 10 × 2,000 = 40,000,000 multiplications, 1.37 ms in NumPy. The same two matrices the other way round, 10 × 2,000 times 2,000 × 10, give a 10 × 10 result: 10 × 2,000 × 10 = 200,000 multiplications, 0.038 ms (practice step 3, part 7).

**The order of a chain.** Grouping does not change the answer, (A B) v = A (B v), but it changes the work. With A and B of shape 2,000 × 2,000 and a vector v of 2,000 numbers: (A B) v first makes the product A B, 2,000³ = 8 billion multiplications, then multiplies by v, 4 million more; A (B v) makes B v (4 million) and then A times that (4 million more): 8 million in all. Measured: **24.4 ms against 0.127 ms, 187 times faster**, for the same numbers. Rule: when a chain ends in a vector, multiply from the vector's side.

**Faster than n³?** In 1969 Volker Strassen found a way to multiply 2 × 2 blocks with 7 multiplications instead of 8, which, applied again and again to blocks of blocks, gives about n^2.81; later methods push the exponent on paper to about 2.37. The libraries we use keep the n³ method: the faster ones have large constant factors, need more memory and round numbers less well. They win their speed from how the n³ steps are done, which is part 8.

### 8. Why NumPy is thousands of times faster

The same products with NumPy's `@` (practice step 3; medians of three runs; GFLOP/s is billions of **floating-point operations**, multiplications and additions of numbers with a decimal point, per second, counted as 2 × n³ for a product of two n × n matrices):

| n | Three loops | NumPy `@` | NumPy faster by | NumPy GFLOP/s |
|---|---|---|---|---|
| 50 | 5.65 ms | 0.012 ms | 462× | 20.4 |
| 100 | 50.5 ms | 0.045 ms | 1,118× | 44.1 |
| 200 | 401 ms | 0.122 ms | 3,318× | 130.5 |
| 500 | (not run) | 0.727 ms | | 343.6 |
| 1,000 | 59 s (predicted) | 3.32 ms | about 18,000× | 602.9 |
| 2,000 | (not run) | 21.7 ms | | 736.3 |
| 4,000 | 1.2 hours (predicted) | 165.6 ms | about 26,000× | 773.1 |

At n = 4,000 NumPy made 64 billion multiplications in a sixth of a second. Four reasons, each measured:

**1. Compiled code instead of the interpreter.** Python runs `total += a[i][k] * b[k][j]` as many small steps: find the row, find the number, check its type, find how to multiply that type, make a new number object for the result, add, make another object. That is the 25 ns per operation of part 7. NumPy hands the whole product to code compiled for the processor, which knows in advance that every number is an 8-byte float64. A trap from the same cause: our three loops over Python lists took 53.6 ms for n = 100; the same loops reading a NumPy array one number at a time, `a[i, k]`, took 328 ms, **6.1 times slower** (part 5 of the script), because each such read builds a new Python number object out of the array's raw bytes. NumPy is fast when it does whole arrays at once, and slow when Python asks it for one number at a time.

**2. BLAS, tuned for this processor.** NumPy does not multiply matrices itself: it calls **BLAS** (Basic Linear Algebra Subprograms), the standard set of functions for vectors and matrices, written since the 1970s, which many libraries provide. `numpy.show_config()` (NumPy's function that prints how it was built) says which one ours uses:

```
blas:
  name: scipy-openblas
  openblas configuration: OpenBLAS 0.3.34.237.2  USE64BITINT DYNAMIC_ARCH NO_AFFINITY
    SkylakeX MAX_THREADS=64
```

So our NumPy 2.5.5 uses **OpenBLAS** 0.3.34 (a free BLAS library). `DYNAMIC_ARCH` means it carries code for many processor families and chooses at start; asked at run time (with `threadpoolctl`, a small library installed with scikit-learn that reports and limits such threads), it says it chose its code for **Haswell**, the Intel family that our Xeon E5-2698 v4 belongs to by its instructions. That code uses **AVX2**, instructions that work on 256 bits at once, 4 float64 numbers (or 8 float32), and **FMA** (fused multiply-add), which computes a × b + c in one instruction. One thread of OpenBLAS reached **48.7 GFLOP/s** on n = 2,000 (part 6 of the script), against about 0.04 GFLOP/s for our loops: 1,200 times more on one core, before any parallel work.

**3. Each number used many times, from the fast memory.** A product of two n × n matrices reads 2 × n² numbers and makes 2 × n³ operations, so each number takes part in about n operations: for n = 1,000, 2 million numbers and 2 billion operations. BLAS cuts the matrices into small blocks that fit into the processor's **caches** (small, very fast memory next to the cores) and does all the work on one block before it fetches the next, like bringing a stack of papers to your desk instead of walking to the shelf for every sheet. A matrix times a vector cannot do this: each number of the matrix is used once, so its speed is set by how fast memory delivers numbers (about 54 GB per second in 'Search by meaning in NumPy'), not by the multiplications. That is why the matrix-matrix product reaches hundreds of GFLOP/s, and why the GFLOP/s grow with n in the table: a small product has too little work per number, and its fixed costs (calling the library, checking shapes, waking the threads) weigh more. NumPy's time grew like n^1.66 from 50 to 200 and like n^2.82 from 1,000 to 4,000: the n³ only shows once the work is big.

**4. Many cores at once.** The server has 2 processors of 20 cores, 80 **logical processors** (each core runs two threads, which share its multiplying units). OpenBLAS was built for at most 64 threads and uses 64. On n = 2,000 (part 6, medians of three runs):

| Threads | Time | GFLOP/s | Faster than one thread |
|---|---|---|---|
| 1 | 328 ms | 48.7 | 1.0× |
| 4 | 95.6 ms | 167.2 | 3.5× |
| 16 | 33.4 ms | 479.4 | 9.8× |
| 64 | 22.2 ms | 721.2 | 14.8× |

Not 64 times: there are 40 real cores, two threads on one core share it, the cores share the memory, and other programs share the server.

**One more factor: the size of the numbers.** In float32 (4 bytes, about 7 correct digits) instead of float64 (8 bytes, about 16 digits), the same product took 10.46 ms against 22.2 ms, **2.1 times faster**: twice as many numbers fit into one AVX2 instruction and into the caches. The largest difference between the two results was 0.0001, on numbers of typical size 35.7. Machine learning usually trains in float32 or smaller; our V100 graphics cards use fp16 (2 bytes), and later phases measure them.

In short: three loops in Python pay the interpreter for every one of n³ steps; NumPy pays it once, and OpenBLAS does the n³ steps in compiled code, 4 numbers per instruction, from the caches, on 64 threads.

### Key terms

| Term | Meaning |
|---|---|
| **Matrix** | A table of numbers in rows and columns; an n × m matrix has n rows and m columns |
| **Shape** | How many rows and columns a matrix has, rows first: (3, 2) is 3 rows of 2 numbers; `m.shape` in NumPy |
| **Matrix-vector product** | M q: one dot product of each row of M with q; an n × m matrix times m numbers gives n numbers |
| **Matrix multiplication** | A B: the number in row i, column j is row i of A dotted with column j of B; (n × m) · (m × p) = (n × p) |
| **Shape rule** | The columns of the left matrix must equal the rows of the right one; the outer sizes give the result's shape |
| **Linear transformation** | A rule that turns vectors into vectors and keeps sums and multiples: M(a + b) = Ma + Mb, M(c a) = c Ma; every matrix makes one |
| **Rotation matrix** | [[cos a, −sin a], [sin a, cos a]]: turns points of a plane by the angle a around (0, 0), keeping lengths |
| **Transpose** | Mᵀ: the matrix with rows and columns swapped; (A B)ᵀ = Bᵀ Aᵀ; `m.T` in NumPy, a view |
| **Identity matrix** | I: 1 on the diagonal, 0 elsewhere; I v = v and A I = A, like multiplying by 1; `np.eye(n)` |
| **Inverse matrix** | The matrix that undoes another: their product is the identity |
| **BLAS** | Basic Linear Algebra Subprograms: the standard functions for vectors and matrices that NumPy calls |
| **OpenBLAS** | A free BLAS library, tuned for each processor family; the one our NumPy uses |
| **GFLOP/s** | Billions of floating-point operations per second; a product of two n × n matrices is about 2 × n³ of them |
| **AVX2 / FMA** | Processor instructions that work on 4 float64 numbers at once / that compute a × b + c in one step |
| **Thread** | One stream of work that the processor runs; BLAS splits a big product over many threads, one per core |
| **Cache blocking** | Cutting matrices into blocks that fit into the processor's fast memory, so each number is reused there |

### Common mistakes

- Multiplying matrices number by number (`A * B` in NumPy) when the matrix product was meant (`A @ B`). The first needs equal shapes and gives a table of products; the second is the row-times-column product of this page.
- Writing B A for A B. The order is part of the meaning: stretch-then-turn is not turn-then-stretch.
- Forgetting that data usually has one example per row, and putting it on the side where columns were expected. Write the shapes next to the code.
- Trusting a product because it ran. A square matrix fits both ways; check one result by hand and test with sizes that are all different.
- Fixing a shape error by transposing whatever makes the error go away. Ask what each axis means (orders, products, totals) and which one must meet which.
- Reading NumPy's "core dimension" error as a bug in NumPy. It is the shape rule: "input operand 1" is the second matrix, "core dimension 0" its rows.
- Multiplying a chain of matrices from the wrong end. (A B) v made 8 billion multiplications where A (B v) made 8 million.
- Writing Python loops over a NumPy array, one number at a time. They were 6.1 times slower than the same loops over lists, and thousands of times slower than `@`.
- Timing a tiny product and calling NumPy slow. At n = 50 its fixed costs dominate (20 GFLOP/s); at n = 4,000 it reached 773 GFLOP/s.
- Expecting 64 threads to be 64 times faster. They were 14.8 times faster: 40 real cores, shared memory, a shared server.

### Read more

- NumPy documentation, [*numpy.matmul*](https://numpy.org/doc/stable/reference/generated/numpy.matmul.html): the `@` operator, how it treats 1-D vectors and stacks of matrices.
- NumPy documentation, [*numpy.show_config*](https://numpy.org/doc/stable/reference/generated/numpy.show_config.html): how to see which BLAS your NumPy uses.
- [OpenBLAS](https://github.com/OpenMathLib/OpenBLAS), the BLAS library behind our NumPy, and [threadpoolctl](https://github.com/joblib/threadpoolctl), the small library that reports and limits its threads.
- Wikipedia, [*Strassen algorithm*](https://en.wikipedia.org/wiki/Strassen_algorithm): 7 multiplications instead of 8, and why libraries rarely use it.
- 3Blue1Brown, [*Essence of linear algebra*](https://www.3blue1brown.com/topics/linear-algebra): short animated lessons that show matrices as transformations of the plane, as in part 3.
- The paper of this phase, Charles Harris and others, *Array programming with NumPy* (Nature, 2020): why arrays, and how NumPy hands work to libraries such as BLAS.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The database is needed only in step 4, and only to read.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/050-matrices-tables-that-transform/`](../../gym/050-matrices-tables-that-transform/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/numbers/matrices.py`](../../src/scratch/numbers/matrices.py) (`src/scratch/` is the project's library of ideas built by hand).

### 1. Fill the four gaps (5 min)

Open [`gym/050-matrices-tables-that-transform/task.py`](../../gym/050-matrices-tables-that-transform/task.py). Its top explains every word. A **matrix** there is a list of rows, `[[1, 2, 3], [4, 5, 6]]`, and `shape()` (given) returns its rows and columns, here `(2, 3)`. Four places are marked `# YOUR CODE`:

1. **`check_shapes(left, right)`**: the shape rule of theory part 5. Unpack the two shapes; if the columns of the left one differ from the rows of the right one, `raise ValueError(...)` (stop with an error) with the message written in the function's text; otherwise return `(n, p)`. About 6 lines.
2. **`matvec(m, v)`**: a matrix times a vector, theory part 2: for every row, add up `row[j] * v[j]`. About 5 lines.
3. **`matmul(a, b)`**: a matrix times a matrix with three loops, theory part 4. About 7 lines.
4. **`transpose(m)`**: rows become columns, theory part 6. Two lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/050-matrices-tables-that-transform
```

Before you write anything: `16 failed`. The tests compare your functions with NumPy's `@` and `.T` on random matrices of many shapes (sizes like 2, 3 and 4, all different, so that a product in the wrong order fails), check the order of the shop and the error message, and check that the identity changes nothing. When you see `16 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run your code (1 min)

```bash
uv run python gym/050-matrices-tables-that-transform/task.py
```

It runs your functions on the examples of the theory, shows your error message on the shape bug, and times your three loops against NumPy. What it printed on our server with the solution:

```
order totals (price, freight, kg): [307.98, 62.52, 31.6]
            (page: [307.98, 62.52, 31.6])
turn (1, 0): [0.0, 1.0]  stretch (1, 1): [2.0, 1.0]
stretch, then turn, (1, 0): [0.0, 2.0] (page: [0, 2])
turn, then stretch, (1, 0): [0.0, 1.0] (page: [0, 1])
matmul(per_unit, orders_as_rows) -> cannot multiply: the left matrix has 3 columns but the right one has 2 rows
with a transpose: [[307.98, 62.52, 31.6], [257.99, 34.64, 23.75]]
n =  50:   125,000 multiplications, yours      6.1 ms, NumPy  0.028 ms
n = 100: 1,000,000 multiplications, yours     54.1 ms, NumPy  0.113 ms
n = 150: 3,375,000 multiplications, yours    190.6 ms, NumPy  0.231 ms
```

Read it: twice the size (50 to 100) made your loops about 9 times slower, close to the 8 of n³. The NumPy times here are single short calls (the median of three), so they jump around; step 3 times them properly, with many calls per timing.

### 3. The full measurement (2 min)

[`time_matmul.py`](../../labs/050-matrices-tables-that-transform/time_matmul.py) uses the finished code of `src/scratch/numbers/` and the timer of `src/scratch/complexity/` ('How fast is your code?'), so it works before you fill your gaps. Open it while it runs: its top lists the seven parts and explains every word. It takes about 30 seconds:

```bash
uv run python labs/050-matrices-tables-that-transform/time_matmul.py
```

What it printed on our server in one run:

```
1. NumPy 2.5.5; logical processors on this server: 80
   blas: openblas 0.3.34.237.2, tuned for Haswell, 64 threads

2. The order of the shop: (3 x 3) per-unit table times (3,) basket
   price, freight, weight = [307.98  62.52  31.6 ]
   two baskets as columns: (3 x 3) times (3 x 2) =
   [[307.98, 257.99], [62.52, 34.64], [31.6, 23.75]]
   per_unit @ orders_as_rows -> ValueError: matmul: Input operand 1 has a mismatch in its core dimension 0, with gufunc signature (n?,k),(k,m?)->(n?,m?) (size 2 is different from 3)
   orders_as_rows @ per_unit.T, shape (2 x 3) times (3 x 3) = (2 x 3), right:
   [[307.98, 62.52, 31.6], [257.99, 34.64, 23.75]]
   orders_as_rows @ per_unit (no transpose): the shapes fit, the numbers are WRONG:
   [[132.55, 174.34, 158.82], [71.54, 86.9, 85.9]]
   transpose() by hand equals NumPy's .T: True

3. Two n x n matrices: three loops (Python lists) against NumPy's @ (median times)
        n   multiplications     three loops    NumPy @      NumPy faster by   NumPy GFLOP/s
       50           125,000        5.662 ms     0.012 ms           462x          20.2
      100         1,000,000       49.091 ms     0.057 ms           868x          35.2
      200         8,000,000      396.218 ms     0.120 ms         3,291x         132.6
      500       125,000,000      (too slow)     0.745 ms                        335.1
    1,000     1,000,000,000      (too slow)     3.352 ms                        596.4
    2,000     8,000,000,000      (too slow)    22.038 ms                        725.8
    4,000    64,000,000,000      (too slow)   167.341 ms                        764.8
   three loops, n = 50: 43.7 million operations per second
   three loops, n = 100: 40.5 million operations per second
   three loops, n = 200: 40.3 million operations per second

4. How the time grows
   three loops, n = 50 to 200: k = 3.06, about n^3: cubic (10x the items, about 1,000x the time)
   three loops predicted for n = 1,000: 56 s, for n = 4,000: 1.1 hours
   NumPy @, n = 50 to 200: k = 1.65, about n^1.5 (10x the items, about 32x the time)
   NumPy @, n = 1,000 to 4,000: k = 2.82, about n^3: cubic (10x the items, about 1,000x the time)

5. Three loops, n = 100: over Python lists against over a NumPy array, number by number
   lists 48.558 ms, NumPy array read one number at a time 303.475 ms (6.2x slower)

6. NumPy @, n = 2,000: threads and number types (median of 7)
    1 threads:  323.913 ms     49.4 GFLOP/s  ( 1.0x one thread)
    4 threads:   93.884 ms    170.4 GFLOP/s  ( 3.5x one thread)
   16 threads:   44.259 ms    361.4 GFLOP/s  ( 7.3x one thread)
   64 threads:   21.816 ms    733.2 GFLOP/s  (14.8x one thread)
   float32, 64 threads: 10.522 ms (2.1x faster than float64)
   largest difference float32 against float64: 0.000100; a typical number of the result: 35.7

7. The order of the work, n = 2,000 (median of 7)
   (A @ B) @ v: 8,004,000,000 multiplications, 24.369 ms
   A @ (B @ v): 8,000,000 multiplications, 0.121 ms
   same answer: True; 202x faster
   (2,000 x 10) @ (10 x 2,000) = (2,000 x 2,000): 40,000,000 multiplications, 1.369 ms
   (10 x 2,000) @ (2,000 x 10) = (10 x 10):       200,000 multiplications, 0.040 ms
```

What to look at:

- **Part 1:** which BLAS your NumPy calls, for which processor family, with how many threads. On another computer this line is the first thing to check when NumPy seems slow.
- **Part 2:** the order of the shop, the error of a shape that does not fit, and the silent bug of a square one.
- **Parts 3 and 4:** the three loops grow like n³ (k near 3) at about 40 million operations per second; NumPy is hundreds of times faster at n = 50 and thousands at n = 200, and its GFLOP/s rise with n.
- **Part 5:** loops over a NumPy array are slower than loops over lists.
- **Part 6:** threads help, but 64 threads are about 15 times one thread, not 64; float32 is about twice as fast as float64.
- **Part 7:** the same answer, 200 times less work, by multiplying from the vector's side; and the same numbers cost 200 times more multiplications when the product is tall times wide.

We ran the script six times. The tables of the theory give the medians of three runs (part 7, added to the script later, of the three runs after); most numbers moved by less than 15% between runs, and one float32 timing came out at 15.8 ms instead of about 10.5 ms, a moment when other programs on the shared server were busy.

### 4. Check the order in the database (1 min)

The per-unit table came from the shop. Ask PostgreSQL (the database that holds the shop, running in the container `orbit-postgres`) through **psql**, its tool for SQL; this only reads, it changes nothing:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -c "
SELECT left(product_id, 8) AS product, count(*) AS units,
       min(price) AS price, min(freight_value) AS freight,
       round(min(product_weight_g) / 1000.0, 2) AS kg
FROM order_items JOIN products USING (product_id)
WHERE order_id = '168d3552147af1da6282c46975968c45'
GROUP BY product_id ORDER BY units DESC, product;"
```

```
 product  | units | price | freight |  kg
----------+-------+-------+---------+------
 00ba6d76 |     2 | 47.99 |   14.36 | 7.85
 ff95ac47 |     2 | 71.00 |   13.52 | 5.30
 cd489785 |     1 | 70.00 |    6.76 | 5.30
```

`order_items` has one row per unit bought, so `count(*)` per product is the basket (2, 2, 1). Now the totals of the order, added up by the database:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -c "
SELECT sum(price) AS price, sum(freight_value) AS freight,
       round(sum(product_weight_g) / 1000.0, 2) AS kg
FROM order_items JOIN products USING (product_id)
WHERE order_id = '168d3552147af1da6282c46975968c45';"
```

```
 price  | freight |  kg
--------+---------+-------
 307.98 |   62.52 | 31.60
```

The same three numbers as P q. The database added up one row per unit; the matrix did the same sums as one dot product per row of P.

### 5. The tests of the finished version (1 min)

```bash
uv run pytest tests/test_scratch_numbers_matrices.py
```

[`tests/test_scratch_numbers_matrices.py`](../../tests/test_scratch_numbers_matrices.py) checks the finished code against the references: `matmul()` and `matvec()` against NumPy's **`@`** on random matrices of many shapes, `transpose()` against **`numpy.transpose`**, `identity()` against **`numpy.eye`**, the rule (A B)ᵀ = Bᵀ Aᵀ, the error message on shapes that NumPy refuses too, and `rotation_2d()` against **SciPy**'s rotations (SciPy is a well-known library of scientific math). On ours: `25 passed` in under a second.

### What you built

- The shape check, the matrix-vector product, the three-loop matrix product and the transpose, written by you: [`gym/050-matrices-tables-that-transform/task.py`](../../gym/050-matrices-tables-that-transform/task.py)
- The finished module in the library of ideas built by hand: `shape()`, `matmul_shape()`, `matvec()`, `matmul()`, `transpose()`, `identity()`, `count_operations()`, `rotation_2d()` and `scaling_2d()` in [`src/scratch/numbers/matrices.py`](../../src/scratch/numbers/matrices.py)
- Tests against NumPy and SciPy: [`tests/test_scratch_numbers_matrices.py`](../../tests/test_scratch_numbers_matrices.py)
- A script that times three loops against NumPy, reads the growth, and measures BLAS, threads, number types and the order of a chain: [`labs/050-matrices-tables-that-transform/time_matmul.py`](../../labs/050-matrices-tables-that-transform/time_matmul.py), with the medians of our runs in [`results.md`](../../labs/050-matrices-tables-that-transform/results.md)
- An answer for Kenji: the night's error means the second matrix had 2 rows where the first had 3 columns, the rule (n × m) · (m × p) = (n × p) broken, most likely data with one example per row put where columns were expected; the fix is a transpose chosen by what each axis means, and the silent case is caught by checking one result by hand and testing with sizes that are all different. A product of (n × m) by (m × p) costs n × m × p multiplications, O(n³) for square matrices: on this server NumPy multiplies two 4,000 × 4,000 matrices in 0.17 s, where Python loops would need over an hour.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **matrix** is a table of numbers, and its **shape** n × m means n rows and m columns; a **vector** is a list of numbers; the **dot product** multiplies two vectors number by number and adds up; `@` is NumPy's matrix product.

**1.** What is the shape of a 2 × 3 matrix times a 3 × 4 matrix?

- A. 2 × 3
- B. 3 × 3
- C. 3 × 4
- D. 2 × 4

**Your answer:**

**2.** The per-unit table P has the rows price, freight and weight, and one column per product; the basket is q = (2, 2, 1). How is the first number of P q, the total price 307.98, computed?

- A. Row 1 of P dotted with the basket: 2 × 47.99 + 2 × 71.00 + 1 × 70.00
- B. Column 1 of P dotted with the basket: 2 × 47.99 + 2 × 14.36 + 1 × 7.85
- C. The sum of all nine numbers of P, times 5 units
- D. 47.99 × 2, the first number times the first number

**Your answer:**

**3.** `per_unit @ orders_as_rows`, with shapes (3, 3) and (2, 3), raised "matmul: Input operand 1 has a mismatch in its core dimension 0 ... (size 2 is different from 3)". What does it mean, and what is a right fix?

- A. NumPy cannot multiply prices; convert them to whole numbers
- B. The second matrix ("operand 1") has 2 rows ("core dimension 0") where the first has 3 columns; the orders are stored one per row, so use `orders_as_rows @ per_unit.T`, (2, 3) · (3, 3) = (2, 3)
- C. The matrices are too small; add a row of zeros
- D. The first matrix must be square; it is not

**Your answer:**

**4.** `orders_as_rows @ per_unit`, without the transpose, ran without any error and gave [[132.55, 174.34, 158.82], ...]. Why is that dangerous, and how do you protect yourself?

- A. The per-unit table is square, so the shapes fit by accident and the numbers mean nothing; check one result by hand (the real order is R$ 307.98) and test with sizes that are all different
- B. It is not dangerous: when NumPy raises no error, the result is right
- C. It is dangerous only for float32 numbers
- D. NumPy rounded the numbers; use more digits

**Your answer:**

**5.** How many multiplications does a 10 × 2,000 matrix times a 2,000 × 10 matrix make?

- A. 100
- B. 2,000
- C. 20,000
- D. 200,000

**Your answer:**

**6.** The three loops took 50.5 ms for two 100 × 100 matrices. About how long should they take for 200 × 200, and why?

- A. About 100 ms: twice the size, twice the time
- B. About 400 ms: n³ multiplications, so twice the size means 2³ = 8 times the work
- C. About 1,600 ms: 2⁴ = 16 times
- D. About 5,000 ms: a hundred times

**Your answer:**

**7.** At n = 200, NumPy's `@` was 3,318 times faster than our three loops. Which explanation is right?

- A. NumPy skips some of the multiplications
- B. NumPy uses the graphics card
- C. NumPy hands the product to OpenBLAS (a BLAS library): compiled code instead of Python's bookkeeping per step, instructions that handle 4 numbers at once, blocks that stay in the fast caches, and 64 threads
- D. NumPy rounds every number to float16

**Your answer:**

**8.** With A and B of shape 2,000 × 2,000 and a vector v of 2,000 numbers, (A @ B) @ v took 24.4 ms and A @ (B @ v) took 0.127 ms. Why?

- A. Both give the same answer, but (A B) v first builds A B with 8 billion multiplications, while A (B v) does two matrix-vector products, 8 million in all
- B. The second one is less precise
- C. The first one ran first and paid a warm-up
- D. A @ (B @ v) uses more threads

**Your answer:**

**9.** R is the turn by 90° ([[0, −1], [1, 0]]) and S the stretch [[2, 0], [0, 1]]. Where do R S and S R send the point (1, 0)?

- A. Both to (0, 2): the order of matrices never matters
- B. Both to (2, 0)
- C. R S to (0, 2) and S R to (0, 1): in R S q, S acts first, so the order of the matrices is the order of the steps, and A B is usually not B A
- D. R S to (1, 0): a turn and a stretch cancel out

**Your answer:**

**10.** A has shape 2 × 3 and B has shape 3 × 4. Which is equal to (A B)ᵀ, the transpose of their product?

- A. Aᵀ Bᵀ
- B. Bᵀ Aᵀ: (4 × 3) · (3 × 2) = (4 × 2), the shape of (A B)ᵀ
- C. A B, because a transpose changes nothing
- D. B A

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Matrix and shape:** a matrix is a table of numbers; its shape n × m means n rows and m columns.
- **Matrix product:** A B, where the number in row i and column j is row i of A dotted with column j of B (the **dot product** multiplies two lists number by number and adds up).
- **Big O:** how the work grows with the size n of the input; O(n³) means twice the size, eight times the work.
- **BLAS:** the standard library of fast vector and matrix functions that NumPy calls.

### Machine learning engineering

**1. What are the shapes of the result when you multiply two matrices, and what does the product cost?**

*The inner sizes must match, the outer ones are the result. Count the multiplications for each number of the result, then for all of them. Say the big O, and what the shapes do to the cost.*

**2. Why is NumPy's matrix product thousands of times faster than three loops in Python?**

*Four reasons: the interpreter, the library NumPy calls, the caches, the cores. Say how you would check which library your NumPy uses.*

**3. Your training script fails with "matmul: Input operand 1 has a mismatch in its core dimension 0". How do you debug it? And what if it does not fail but gives wrong numbers?**

*Read the error as the shape rule. Print the shapes, say what each axis means, fix by meaning. Then think of square matrices.*

**4. What is a linear transformation? Give an example.**

*Two rules about sums and multiples. A turn of the plane, or a table that turns a basket into totals. What the columns of the matrix are.*

**5. Does the order of matrix multiplication matter?**

*Two different questions: A B against B A, and (A B) C against A (B C). One changes the answer, the other changes the work.*

### Coding round

**6. Multiply two matrices without NumPy.**

*Check the shapes first. Three loops: rows of the first, columns of the second, the inner position. Say the complexity at the end.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: shapes and matrix products come back in the bank questions of later iterations, such as 'Broadcasting: math without loops' (rewriting loops as one NumPy expression) and the linear models of this course, whose predictions are a matrix times a vector.

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 050 | [Matrices: tables that transform](phase-05-numbers-and-gradients/050-matrices-tables-that-transform.md) | Scratch | 7/10 | 9/10 | 2027-02-09 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 050 · Matrices: tables that transform | Product of two n × n float64 matrices, three loops in Python (scratch.numbers.matrices) against NumPy's @ (OpenBLAS 0.3.34, 64 threads) | three loops: n = 200 in 401 ms, k = 3.08 (cubic), about 40 million operations/s | NumPy: n = 200 in 0.122 ms (3,318× faster), n = 4,000 in 165.6 ms (773 GFLOP/s); 1 thread 48.7 GFLOP/s | `uv run python labs/050-matrices-tables-that-transform/time_matmul.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 050: matrices, tables that transform"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'How fast is your code?', theory part 4: twice the size made it 16 ÷ 2 = 8 times slower, and k = log(8) / log(2) = 3, because 2³ = 8. Read it "twice the size, eight times the time": cubic growth. This page meets exactly that growth: three loops one inside another, the product of two n × n matrices.
*Why not the others:* A: k = 1 would mean twice the time for twice the size, 4 ms. B: k = 1.5 would give about 2.8 times, 5.7 ms. C: k = 2 would give 4 times, 8 ms.

**2. D.** Taught in 'How fast is your code?', theory part 3, rule 5: reading the clock itself costs tens of nanoseconds, so a call of 0.01 ms timed alone is partly noise. Put many calls into one timing (timeit's **autorange**: 1, 2, 5, 10, ... calls until a timing lasts at least 0.2 s), divide, and take the median of several such timings. The lab of this page does this for NumPy's product of two 50 × 50 matrices, which takes about 0.012 ms.
*Why not the others:* A: `time.time()` is the wall clock, which can jump; and one timing is one sample of the noise. B: multiplying a noisy number does not remove its noise. C: `tracemalloc` slows code down while it runs; never time and trace at once.

**3. B.** Taught in 'How fast is your code?', theory part 7: loops one after another add, loops one inside another multiply. n orders, each with m products, is n × m steps: O(n × m). The product of two matrices has three such loops, one inside the other, and this page counts n × m × p.
*Why not the others:* A: O(n + m) would be two loops one after the other. C: both sizes count; twice the catalogue means twice the work. D: a log appears when the work is halved at each step, not here.

**4. A.** Taught in 'Embeddings: meaning as numbers', theory parts 3 and 5: 2 × 1 + (−1) × 2 + 0 × 5 = 2 − 2 + 0 = 0. A dot product of 0 means a cosine similarity of 0 (the cosine is the dot product divided by both lengths): the two vectors stand at a right angle. A matrix times a vector, on this page, is one such dot product per row.
*Why not the others:* B: 7 is 2 + 5, not a dot product; and pointing the same way would give a cosine near 1. C: opposite directions give a negative cosine; this one is 0. D: (2, −2, 0) is the list of products before adding them up; the dot product is one number.

**5. C.** Taught in 'Embeddings: meaning as numbers', theory part 4: the length is the square root of the vector's dot product with itself, √(2 × 2 + 3 × 3 + 6 × 6) = √49 = 7. It is Pythagoras' rule in three dimensions. A turn of the plane, on this page, keeps every length.
*Why not the others:* A: the sum of the numbers is not a length; (3, −3) would have the sum 0 and a length of 4.2. B: the largest number is only one side of the box. D: 49 is the squared length; the square root is missing.

**6. D.** Taught in 'Search by meaning in NumPy', theory part 4: `matrix.T` is the transpose, the same numbers read with rows and columns swapped, and NumPy makes it as a view, without copying, so `np.shares_memory(matrix, matrix.T)` printed True. This page uses the transpose to fix shapes that do not fit.
*Why not the others:* A: doubling would be `matrix * 2`. B: sorting is `np.sort`, and it copies. C: reversing the rows is `matrix[::-1]`.

**7. C.** Taught in 'Search by meaning in NumPy', theory part 4: the loop calls `np.dot` a million times, and each call pays the interpreter's bookkeeping once (find the function, check the types and shapes, make a result object); `matrix @ query` pays it once and does all rows in compiled code. That is reason 1 of this page's part 8, and the lab measures its extreme: three loops in pure Python at 25 ns per operation.
*Why not the others:* A: `np.dot` gives the same numbers. B: everything was in memory. D: the scores were not sorted in that loop.

**8. B.** Taught in 'Search by meaning in NumPy', theory part 4: the product is handed to OpenBLAS, which splits the rows over many processor cores; with one thread it took 312 ms, with all of them 76 ms. This page measures the same on a matrix-matrix product: 14.8 times faster with 64 threads than with one.
*Why not the others:* A: one thread gives the same numbers, only later. C: the data was in memory both times; the difference was the number of threads, set on purpose. D: threads change who computes, not how precisely.

**9. A.** Taught in 'Joins and their traps', theory part 3: a CROSS JOIN pairs every row of the left table with every row of the right one, m × n rows: 3,095 × 71 = 219,745, every seller with every category. The matrix product does the same pairing: every row of A meets every column of B, which is why its result has n × p numbers.
*Why not the others:* B: `category_translation` has 71 rows, one per category, without repeats. C: no join copies tables a fixed number of times. D: an index changes how fast rows are found, never how many rows a join gives.

**10. A.** Taught in 'How a language model works', theory part 4: a matrix of 4,096 rows and 12,288 columns holds 4,096 × 12,288 = 50,331,648 numbers, about 50.3 million; three of them per layer, times 36 layers, is two thirds of Qwen3-8B. Multiplying a token's vector (4,096 numbers) by one of them costs 4,096 × 12,288 multiplications, the count of this page's part 7.
*Why not the others:* B: adding rows and columns gives the length of the border, not the number of cells. C: 4,096 × 4,096 is the query matrix of attention. D: 12,288 × 12,288 is no matrix of the model.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** The rule (n × m) · (m × p) = (n × p): the inner sizes (3 and 3) match, and the outer ones (2 and 4) are the shape of the result. Each of the 2 × 4 = 8 numbers is a row of the first matrix (3 numbers) dotted with a column of the second (3 numbers).
*Why not the others:* A: that is the shape of the first matrix. B: the inner sizes disappear from the result. C: that is the shape of the second matrix.

**2. A.** Number i of a matrix times a vector is row i dotted with the vector. Row 1 of P holds the prices of one unit of A, B and C; the basket says 2, 2 and 1 units: 95.98 + 142.00 + 70.00 = 307.98. The shop's payment, R$ 370.51, is this plus the freight, 62.52, and one cent of rounding.
*Why not the others:* B: column 1 holds price, freight and weight of product A; mixing them makes no sense, and in P q the columns are weighted by the basket, not dotted with it. C: the sum of all numbers ignores which product was bought how often. D: that is the first of three products of the dot product.

**3. B.** NumPy counts from 0, so "input operand 1" is the second matrix and "core dimension 0" its rows. It has 2 rows, the first matrix has 3 columns, and the rule needs them equal. The orders are stored one per row (2 orders × 3 products), so they must meet the per-unit table through its products: `orders_as_rows @ per_unit.T`, (2 × 3) · (3 × 3) = (2 × 3), one order per row, [[307.98, 62.52, 31.60], [257.99, 34.64, 23.75]].
*Why not the others:* A: NumPy multiplies decimal numbers; the problem is the shapes. C: a row of zeros would make the shapes fit and the numbers wrong. D: the product needs matching inner sizes, not square matrices.

**4. A.** (2 × 3) · (3 × 3) fits, so NumPy cannot know that the axes mean the wrong things: each "total" mixes a price, a freight and a weight. Square matrices and sizes that happen to be equal hide such bugs. Check one result against a fact (the real order is R$ 307.98, not 132.55), and test with sizes that are all different, so that a wrong order fails loudly.
*Why not the others:* B: NumPy checks shapes, not meanings. C: the bug is the same in any number type. D: nothing was rounded; the numbers are exact products of the wrong pairs.

**5. D.** n × m × p = 10 × 2,000 × 10 = 200,000: the result has 10 × 10 = 100 numbers, each a dot product of 2,000 pairs. The same two matrices the other way round, (2,000 × 10) · (10 × 2,000), make 40,000,000 multiplications for a 2,000 × 2,000 result: 1.37 ms against 0.038 ms on our server. Shapes decide the cost.
*Why not the others:* A: 100 is the number of results, not of multiplications. B: 2,000 is one dot product. C: 20,000 would be 10 × 2,000, one row of results.

**6. B.** Two n × n matrices need n³ multiplications: 1,000,000 for n = 100, 8,000,000 for n = 200. Twice the size, 2³ = 8 times the work: about 8 × 50.5 = 404 ms. We measured 401 ms (median of three runs), and an exponent of 3.08 through three sizes.
*Why not the others:* A: that would be linear growth, O(n). C: n⁴ has no loop to come from; there are three. D: a hundred times would be 10 times the size squared, or twice the size to the power 6.6.

**7. C.** All four reasons were measured: Python does about 40 million operations per second in the loops (25 ns each, mostly bookkeeping); one thread of OpenBLAS reached 48.7 GFLOP/s on n = 2,000 thanks to compiled code, AVX2 and FMA instructions (4 float64 numbers per instruction, multiply and add in one step) and blocks kept in the caches; 64 threads made it 14.8 times faster again. `numpy.show_config()` showed which BLAS: OpenBLAS 0.3.34.
*Why not the others:* A: NumPy makes all n³ multiplications; its result equals ours. B: NumPy runs on the processor; graphics cards need other libraries, such as PyTorch. D: the product was in float64; float32, measured separately, was 2.1 times faster still.

**8. A.** (A B) C = A (B C) always gives the same answer, but not the same work. (A B) v makes the full product A B first, 2,000³ = 8 billion multiplications, then 4 million for times v. A (B v) makes B v (4 million) and then A times that vector (4 million). 187 times faster in our runs. When a chain ends with a vector, multiply from the vector's side.
*Why not the others:* B: both results agreed (`np.allclose` printed True). C: the timer warms up and takes the median of seven timings for each. D: both use the same OpenBLAS threads; the difference is a thousand times fewer multiplications.

**9. C.** In R S q, the matrix next to q acts first. R S: S sends (1, 0) to (2, 0), then R turns it to (0, 2). S R: R sends (1, 0) to (0, 1), then S stretches only x, so (0, 1) stays. Stretch-then-turn makes a tall rectangle of the unit square, turn-then-stretch a wide one. The order of matrices is the order of the steps.
*Why not the others:* A: numbers can be multiplied in any order, matrices usually not. B: (2, 0) is what S alone does. D: a turn and a stretch do not undo each other; only an inverse does.

**10. B.** The transpose of a product reverses the order: (A B)ᵀ = Bᵀ Aᵀ. The shapes check it: A B is 2 × 4, so its transpose is 4 × 2; Bᵀ Aᵀ is (4 × 3) · (3 × 2) = (4 × 2). The fix of the shape bug used it: `orders_as_rows @ per_unit.T` is the transpose of `per_unit @ orders_as_rows.T`.
*Why not the others:* A: Aᵀ Bᵀ would be (3 × 2) · (4 × 3), which does not even fit. C: a transpose swaps rows and columns; A B (2 × 4) and its transpose (4 × 2) have different shapes. D: B A is (3 × 4) · (2 × 3), which does not fit either.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What are the shapes of the result when you multiply two matrices, and what does the product cost?

- **Shapes:** (n × m) · (m × p) = (n × p). The **inner dimensions** must match, because each number of the result is the dot product of a row of the left matrix and a column of the right one, both of length m; the **outer dimensions** give the result's shape. A matrix times a vector: (n × m) · (m) = (n).
- **Cost:** n × p results, each m multiplications and m − 1 additions: **n·m·p multiplications**, about **2·n·m·p floating-point operations** (FLOPs). For square n × n: n³, **O(n³)**, so twice the size is eight times the work. Memory for the result: n × p numbers. A matrix times a vector: O(n × m).
- **Measured:** our three loops, n = 100 to 200, took 50.5 ms and 401 ms (k = 3.08); NumPy did n = 4,000 (64 billion multiplications) in 0.17 s, at 773 GFLOP/s.
- **Shapes decide the cost:** (2,000 × 10) · (10 × 2,000) is 40 million multiplications, (10 × 2,000) · (2,000 × 10) only 200,000. In a chain, the grouping matters: (A B) v made 8 billion multiplications, A (B v) 8 million, the same answer 187 times faster. Choosing the grouping of a long chain is the classic **matrix chain ordering** problem, solved by dynamic programming.
- **Below n³:** Strassen's algorithm (about n^2.81) and later ones (about n^2.37 on paper) exist, but libraries keep the n³ method, organized for the hardware.

#### 2. Why is NumPy's matrix product thousands of times faster than three loops in Python?

- **The interpreter:** each Python step checks types, looks up how to multiply, and makes new objects; our loops did about 40 million operations per second, 25 ns each. NumPy makes one call and does the whole product in compiled code.
- **BLAS:** NumPy calls a BLAS library (Basic Linear Algebra Subprograms); ours is **OpenBLAS 0.3.34**, as `numpy.show_config()` prints, with code chosen at start for the processor family (Haswell here): **SIMD** instructions (one instruction on several numbers; AVX2 handles 4 float64) and **FMA** (a × b + c in one step). One thread: 48.7 GFLOP/s, about 1,200 times our loops.
- **Caches:** a matrix product reads 2n² numbers and does 2n³ operations, so BLAS **blocks** the matrices into tiles that fit the caches and reuses each number many times. A matrix-vector product cannot, and is limited by memory speed instead.
- **Threads:** 64 threads were 14.8 times faster than one on n = 2,000 (40 real cores, shared memory).
- **Number type:** float32 was 2.1 times faster than float64.
- **The trap:** loops over a NumPy array element by element were 6.1 times slower than over Python lists. Vectorize whole operations; never index one number at a time in a hot loop.

#### 3. Your training script fails with "matmul: Input operand 1 has a mismatch in its core dimension 0". How do you debug it? And what if it does not fail but gives wrong numbers?

- **Read the error:** operand 1 is the second argument (NumPy counts from 0); core dimension 0 is its rows; the signature `(n?,k),(k,m?)->(n?,m?)` is the rule (n × k) · (k × m); "size 2 is different from 3" names the two inner sizes.
- **Print the shapes** of both arguments right before the line, and say what each axis means: examples, features, outputs. The usual cause: data with one example per row placed where columns were expected, or a weight matrix stored as (outputs × inputs) where (inputs × outputs) was expected.
- **Fix by meaning, not by trial:** choose the transpose or the order that makes the right axes meet (`X @ W.T` against `W @ X.T`), and write the shapes as a comment; add `assert out.shape == (n, k)`.
- **The silent case:** when the matrices are square or two sizes happen to be equal, the wrong product fits and runs. Check one result by hand against a known fact (our real order: R$ 307.98, not 132.55), and test with sizes that are all different (2, 3, 4), so a wrong order fails loudly. Beware of 1-D arrays too: NumPy may **broadcast** (stretch arrays to fit) instead of failing.

#### 4. What is a linear transformation? Give an example.

- **Definition:** a rule T that turns vectors into vectors and keeps sums and multiples: T(a + b) = T(a) + T(b) and T(c a) = c T(a). It keeps the zero vector in place.
- **Every matrix makes one, and every one is a matrix:** an n × m matrix sends vectors of m numbers to vectors of n numbers; its **columns** are where the simple vectors (1, 0, ...), (0, 1, ...) land.
- **Examples:** the turn of the plane by 90°, [[0, −1], [1, 0]], sends (1, 0) to (0, 1); a stretch [[2, 0], [0, 1]] doubles x. A business one: the per-unit table of an order (price, freight, weight per unit of each product) turns a basket (2, 2, 1) into totals (307.98, 62.52, 31.60); two baskets together cost the sum.
- **Not linear:** adding a fixed fee, M q + b, is **affine** (linear plus a shift); a neural network's layer is affine, and the non-linear function between layers is what stops a chain of layers from collapsing into one matrix.

#### 5. Does the order of matrix multiplication matter?

- **Swapping, A B against B A: yes, it changes the answer** (when both even fit). Stretch-then-turn sends (1, 0) to (0, 2), turn-then-stretch to (0, 1). Matrix multiplication is not **commutative**.
- **Grouping, (A B) C against A (B C): the answer is the same** (it is **associative**), **but the work is not.** With 2,000 × 2,000 matrices and a vector, (A B) v took 24.4 ms and A (B v) 0.127 ms. Multiply from the vector's side; for a long chain, the best grouping is found by dynamic programming (matrix chain ordering).
- **The transpose reverses the order:** (A B)ᵀ = Bᵀ Aᵀ, which the shapes confirm.

#### 6. Multiply two matrices without NumPy.

- **The code:**

```python
def matmul(a, b):
    n, m = len(a), len(a[0])
    if len(b) != m:
        raise ValueError(f"cannot multiply {n}x{m} by {len(b)}x{len(b[0])}")
    p = len(b[0])
    c = [[0.0] * p for _ in range(n)]
    for i in range(n):
        for j in range(p):
            total = 0.0
            for k in range(m):
                total += a[i][k] * b[k][j]
            c[i][j] = total
    return c
```

- **Say the complexity:** O(n·m·p) time, O(n·p) extra space for the result; O(n³) for square matrices.
- **Small improvements worth naming:** build the result as new lists (`[[0.0] * p for _ in range(n)]`, never `[[0.0] * p] * n`, which repeats one row n times); loop in the order i, k, j so the inner loop walks along rows of b, which is friendlier to caches in compiled languages; or transpose b first so each result is `sum(x * y for x, y in zip(row, col))`.
- **Test it** against `numpy` on random matrices of shapes like (2, 3) and (3, 4), and on the identity.

### Answers: practice

The four gaps of `gym/050-matrices-tables-that-transform/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `check_shapes()`, before `return (0, 0)` (replace that line):

```python
n, m_left = left
m_right, p = right
if m_left != m_right:
    raise ValueError(
        f"cannot multiply: the left matrix has {m_left} columns "
        f"but the right one has {m_right} rows"
    )
return (n, p)
```

The inner sizes must be equal; the outer ones are the shape of the result. The message names both numbers, so whoever reads it knows which side to look at.

**Gap 2**, in `matvec()`, before `return result`:

```python
for row in m:
    total = 0.0
    for j in range(len(v)):
        total += row[j] * v[j]
    result.append(total)
```

One dot product per row: n × k multiplications for an n × k matrix.

**Gap 3**, in `matmul()`, before `return c`:

```python
m = len(b)
for i in range(n):
    for j in range(p):
        total = 0.0
        for k in range(m):
            total += a[i][k] * b[k][j]
        c[i][j] = total
```

Row i of a with column j of b, for every i and j: n × m × p multiplications. `c` was made with one new list per row; `[[0.0] * p] * n` would put the same row n times, and writing one number would change all rows.

**Gap 4**, in `transpose()`, before `return []` (replace that line):

```python
n, k = shape(m)
return [[m[i][j] for i in range(n)] for j in range(k)]
```

Row j of the result is column j of m. A shorter Python spelling is `[list(col) for col in zip(*m)]`: `zip(*m)` walks the rows side by side and gives the columns.

---

<!-- nav:start -->
**Previous:** [049 · Vectors: lists of numbers with a direction](049-vectors-lists-of-numbers-with-a-direction.md) · **Next:** [051 · Broadcasting: math without loops](051-broadcasting-math-without-loops.md) · [Phase 05: Numbers, vectors and gradients](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 4 iterations)
<!-- nav:end -->
