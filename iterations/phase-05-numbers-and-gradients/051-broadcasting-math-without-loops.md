# 051 · Broadcasting: math without loops

`ML` · `Scratch` · [Phase 05: Numbers, vectors and gradients](README.md) · 30 minutes

**Goal:** compute the distance between every pair of 5,000 real places of the shop (25 million pairs) without a single Python loop. Get the units right first (degrees on a map are not kilometres), then time two loops against NumPy, learn the rule that lets NumPy combine a column with a row into a whole table, and write that rule, the pairwise distance and a famous shortcut yourself. Meet the trap of two arrays that secretly share one piece of memory, and see how a table really lies in memory.

**You will learn:** what vectorization is, and why it is sometimes 15 and sometimes thousands of times faster than a loop; the broadcasting rule, step by step, with the shapes written out; the silent trap of a row and a column; what `axis=0`, `axis=1` and `keepdims` do, shown by centering the columns of a table; three ways to get every pairwise distance, the trick |a − b|² = |a|² + |b|² − 2 a · b, and the three ways rounding can break it; how much memory a 5,000 × 5,000 answer and its helpers take; views and copies, `np.shares_memory` and `.copy()`; and the memory layout: rows stored one after another, strides, and why reading a table down its columns is four times slower than along its rows.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **NumPy array:** NumPy (the Python library for fast math on tables of numbers) keeps numbers in an **array**: all of one type, side by side in one block of memory. A 1-D array is a list of numbers, a 2-D array a table.
- **Vector, dot product, norm:** a **vector** is a list of numbers, such as (3, 4); the **dot product** a · b multiplies two vectors number by number and adds the products; the **norm** (length) |a| is the square root of a · a, so |(3, 4)| = 5 ('Vectors: lists of numbers with a direction').
- **Matrix, shape, transpose, matrix multiplication:** a **matrix** is a table of numbers; its **shape** gives its sizes, (5000, 2) is 5,000 rows of 2 numbers; the **transpose** `B.T` turns rows into columns; the **matrix product** `A @ B.T` puts the dot product of row i of A and row j of B in row i, column j ('Matrices: tables that transform').
- **Big O, median:** O(n²) means the work grows with the square of the size: twice the places, four times the pairs; a **median** is the middle value of several timings after sorting, so one slow run does not count ('How fast is your code?').
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers.

> **From Tomás, head of rides:** We want to cut Brazil into delivery zones for our couriers, and every method we tried starts with the same table: how far each zip code area is from every other one. Our analyst's script with two loops takes long enough that she goes for coffee, and we will rerun it every night as areas change. Can you make it fast, tell me how much memory the table needs, and make sure the kilometres are real kilometres?

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill four gaps in the code, then run it on 5,000 real places | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: most to NumPy search ('Search by meaning in NumPy'), vectors ('Embeddings: meaning as numbers') and timing ('How fast is your code?'), which this iteration builds on, and one to the first look at the shop's distances ('Look before you model'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 051` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **vector** is a list of numbers; a **matrix** is a table of numbers; **NumPy** is the Python library for fast math on such tables; a **loop** repeats the same steps for each item.

**1.** *(review: 'Search by meaning in NumPy')* One `matrix @ query` over a million vectors took 312 ms when NumPy could use only one thread (one line of work on one processor core), and 76 ms when it could use all of them. What does that show?

- A. The fast run used the graphics card
- B. NumPy kept the answer of the first run and returned it again
- C. The second run was faster only because its data was already in memory
- D. NumPy hands the matrix product to OpenBLAS, a fast library of linear algebra that splits the rows over many processor cores

**Your answer:**

**2.** *(review: 'Search by meaning in NumPy')* How much memory do a million vectors of 1,024 float32 numbers (4 bytes each) take?

- A. About 410 MB
- B. About 4.1 GB
- C. About 8.2 GB
- D. About 41 GB

**Your answer:**

**3.** *(review: 'Search by meaning in NumPy')* The product of a million vectors read their 4.1 GB in 76 ms, about 54 GB per second. What limits its speed?

- A. How fast the memory can deliver the numbers to the processor, not the multiplications
- B. The number of multiplications the processor can do per second
- C. The time Python needs to start the function
- D. The time to sort the scores afterwards

**Your answer:**

**4.** *(review: 'Embeddings: meaning as numbers')* What is the Euclidean distance (the straight-line distance) between a = (1, 2) and b = (4, 6)?

- A. 3
- B. 4
- C. 5
- D. 7

**Your answer:**

**5.** *(review: 'Embeddings: meaning as numbers')* What is the dot product of a = (1, 2, 3) and b = (4, 5, 6)?

- A. 6
- B. 15
- C. 21
- D. 32

**Your answer:**

**6.** *(review: 'How fast is your code?')* The search for repeated customers took 218 ns (nanoseconds, billionths of a second) per order on a list of one order, and 49 ns per order on 1,000 orders. Why so much more per order on the tiny list?

- A. Each call has a fixed cost (calling the function, making two empty sets, returning the answer) that is the same for 1 order as for 1,000, and one order carries all of it
- B. The first order of a list is always the slowest to look up
- C. Python checks a list of one item twice
- D. The clock is more precise for long timings, so short ones look slower

**Your answer:**

**7.** *(review: 'How fast is your code?')* For 1,000 and 10,000 orders, the two loops needed 0.5 kB of extra memory both times, while sorting needed 11.8 kB and 117.2 kB, and the set 40.5 kB and 640.5 kB. What is the extra space of each, in **big O** (how it grows with the number of orders n)?

- A. O(1) for all three: memory is cheap
- B. O(n) for the two loops, O(1) for the other two
- C. O(1) for the two loops; O(n) for sorting and for the set
- D. O(n²) for the two loops, O(n) for the other two

**Your answer:**

**8.** *(review: 'How fast is your code?')* The set search took 86 ns per order on 10,000 orders and 103 ns per order on 100,000. Why more per order on the bigger list?

- A. The set had to be sorted first
- B. The set of 100,000 ids no longer fits into the processor's small fast memory (its caches), so more lookups wait for the slower main memory
- C. Python's set gets slower after 50,000 items by design
- D. The bigger list had more repeated customers to report

**Your answer:**

**9.** *(review: 'Look before you model')* Looking at the delivery data, 4 orders had a distance from seller to customer above 4,000 km, more than the width of Brazil. What did that page conclude?

- A. Some sellers ship from abroad, and those orders must be removed from the shop
- B. A few map points in `geolocation` (the table of map positions of zip code areas) are wrong; such odd values are noted at once and treated later
- C. The distance formula breaks for long distances
- D. The distance was stored in metres instead of kilometres

**Your answer:**

**10.** *(review: 'Meet the data: load the shop into Postgres')* Loading `orders` (17.7 MB of CSV, a text file with one row per line) took about as long as loading `geolocation` (61.3 MB), a file three and a half times bigger. Why?

- A. `geolocation` was loaded from a faster disk
- B. `orders` has more columns, and every column costs the same time
- C. The database loads the files in alphabetical order and slows down at the end
- D. For every row of `orders` the database checks a primary key and a foreign key; `geolocation` has no keys, so there is nothing to check

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why degrees are not kilometres, how much faster NumPy is than loops for this job, the broadcasting rule, axes, three ways to get every distance and a famous trick, views and copies, and how a table lies in memory. Every new word is explained the first time it appears. Every number comes from the shop's database on this server, from the commands of the practice.

### 1. The job: every pair of 5,000 places

Tomás needs a table D with one row and one column per zip code area: the number in row i, column j, written D[i, j], is the distance from area i to area j. Such a table is called a **pairwise distance** table ("pairwise": for every pair). For n places it has n × n numbers; read "n times n". For n = 5,000: 5,000 × 5,000 = **25,000,000** numbers. Half of them are repeats (the distance from i to j equals the distance from j to i), and the diagonal (i to i) is 0, so there are n × (n − 1) / 2 = 12,497,500 different pairs. It is the CROSS JOIN of 'Joins and their traps': every row with every row.

**The places.** The shop's table `geolocation` has 1,000,163 rows: map positions (**latitude**, how far north or south, and **longitude**, how far east or west, both in degrees) of 19,015 zip code areas, many rows per area. The shop's data (Olist's public Brazilian e-commerce data) was loaded and confirmed, with its size and license, in 'Meet the data: load the shop into Postgres'. 42 of its rows lie outside the box of Brazil (in Europe, in Mexico): wrong points, which we leave out. We take the mean position of each area's rows, which leaves 19,010 areas, and pick 5,000 of them at random. The random numbers start from a fixed **seed** (51), the start value of the random number generator, so every run picks the same 5,000. They reach from 32.18° south to 2.99° north and from 71.69° to 34.83° west: almost all of Brazil.

### 2. Degrees are not kilometres

A latitude and a longitude are **angles**, measured from the centre of the Earth, not distances. A degree of latitude is always about the same length:

> one degree of latitude = 2 × π × R ÷ 360

Read it as: "the whole way round the Earth, two times pi times the radius, divided by the 360 degrees of a full circle". π (pi) is 3.1416, and R, the mean radius of the Earth, is 6,371 km: 2 × 3.1416 × 6,371 ÷ 360 = **111.2 km**. A degree of longitude is that much only at the equator: the circles that run east to west around the Earth get smaller towards the poles, by the factor cos(latitude) (the cosine, a number from school trigonometry that is 1 at 0° and 0 at 90°). At our northernmost area (2.99° north) a degree of longitude is **111.0 km**, at our southernmost (32.18° south) **94.1 km**.

So the straight-line distance between two pairs of degrees, √((Δlat)² + (Δlng)²), is not kilometres, and no single number turns it into kilometres: over the pairs of our 5,000 areas more than 50 km apart, one "degree of straight line" was anything from **94.6 to 111.2 km**. It even changes which place is nearest: for 133 of the 5,000 areas, the nearest other area by degrees is not the nearest one in kilometres. Δ (the Greek letter delta) means "the difference of".

There are two honest ways out, and we measured both against each other:

- **A flat map in kilometres.** Turn each place into x and y in km: y = R × latitude, x = R × longitude × cos(φ₀), with the angles in radians (the unit of angles that sine and cosine use in code: 180° = π radians) and φ₀ (phi zero) the middle latitude of all places. It is like unrolling the Earth onto a sheet of paper. Close to φ₀ it is good; far from it, a degree of longitude is drawn too long or too short. On our places its median error was **0.55%**, its largest **11.1%** (pairs more than 50 km apart), and it changed the nearest neighbour of 67 areas.
- **The haversine formula**, the distance along the surface of a ball. This is what we use for Tomás: Brazil is about 4,000 km across (our two farthest areas are 4,066 km apart), too big for one flat sheet. The Earth is not a perfect ball (it is a little flatter at the poles), so even the haversine distance can be off by up to about 0.5% (Wikipedia's page on the formula, in Read more); for delivery zones that is far below what matters.

The haversine formula, for two places with latitudes φ₁, φ₂ and longitudes λ₁, λ₂ (lambda), all in radians:

> h = sin²(Δφ ÷ 2) + cos φ₁ × cos φ₂ × sin²(Δλ ÷ 2)
>
> distance = 2 × R × arcsin(√h)

Read it as: "h is the sine of half the difference in latitude, squared, plus the cosine of the first latitude times the cosine of the second latitude times the sine of half the difference in longitude, squared. The distance is two times the radius times the arcsine of the square root of h." sin² x means (sin x)², and arcsin is the angle whose sine is the given number. Why it works is explained in 'Features from time and place'; here it is a tool, the same one Orbit's delivery model uses (`distance_km()`, from 'The first model, end to end').

**A worked example: São Paulo (−23.55, −46.63) to Rio de Janeiro (−22.91, −43.17).** In radians: φ₁ = −0.41103, φ₂ = −0.39985; Δφ = 0.01117, Δλ = 0.06039. Then sin²(0.01117 ÷ 2) = 0.0000312; cos φ₁ × cos φ₂ = 0.91671 × 0.92112 = 0.84440; sin²(0.06039 ÷ 2) = 0.000911. So h = 0.0000312 + 0.84440 × 0.000911 = 0.000801, √h = 0.02830, arcsin(0.02830) = 0.02830, and the distance is 2 × 6,371 × 0.02830 = **360.6 km**.

### 3. Vectorization, measured: two loops against NumPy

**Vectorization** means doing one operation on a whole array at once, in **compiled code** (code turned into the processor's own instructions before it runs), instead of a Python loop over its numbers. You met it in 'Search by meaning in NumPy', where `matrix @ query` was 5,540 times faster than a pure Python loop. Here is the loop version of Tomás's table, from `haversine_loop()` in [`src/scratch/numbers/broadcasting.py`](../../src/scratch/numbers/broadcasting.py) (shortened):

```python
for i in range(n):  # every place ...
    for j in range(n):  # ... against every place
        h = (
            sin((phi[j] - phi[i]) / 2) ** 2
            + cos_phi[i] * cos_phi[j] * sin((lam[j] - lam[i]) / 2) ** 2
        )
        row.append(2 * R * asin(sqrt(h)))
```

And here is the vectorized version, `haversine_matrix()`: the same formula, with no loop at all. The places go in once as a **column** (shape (5000, 1)) and once as a **row** (shape (1, 5000)):

```python
phi1, lam1 = np.radians(lat)[:, None], np.radians(lng)[:, None]  # columns, shape (5000, 1)
phi2, lam2 = np.radians(lat)[None, :], np.radians(lng)[None, :]  # rows, shape (1, 5000)
h = np.sin((phi2 - phi1) / 2) ** 2 + np.cos(phi1) * np.cos(phi2) * np.sin((lam2 - lam1) / 2) ** 2
distance = 2 * R * np.arcsin(np.sqrt(h))  # shape (5000, 5000): every pair at once
```

`[:, None]` adds a direction of size 1: a list of 5,000 numbers becomes a column of 5,000 rows and 1 column. Why a column minus a row gives a whole table is the rule of part 4.

**What we measured** (practice step 3; each number is the median of the medians of three runs; ms is a millisecond, a thousandth of a second, and s a second):

| Places | Pairs | Two Python loops | NumPy, no loop |
|---|---|---|---|
| 500 | 250,000 | 161 ms | |
| 1,000 | 1,000,000 | 666 ms | |
| 2,000 | 4,000,000 | 2,722 ms | |
| 5,000 | 25,000,000 | predicted 17.0 s, measured **17.2 s** | **1,139 ms** |

The loops grow like n²: twice the places, four times the pairs, and the time grew 3.9 to 4.3 times from 1,000 to 2,000 places (the exponent k of 'How fast is your code?' between 1.95 and 2.10 in the three runs). **The extrapolation, honestly:** the time for 5,000 places was predicted from 2,000 as 2,722 ms × (5,000 ÷ 2,000)² = 2,722 ms × 6.25 = 17.0 s, assuming the same time per pair. Then we ran the loops on all 5,000 once in each of six runs: 17.1 to 18.0 s in five of them, close to the prediction, and 23.1 s in one, most likely because other programs were busy on the server at that moment. At 5,000 places the loops also build 25 million Python numbers, about 1 GB of memory (part 6), which can cost extra time that the small sizes never show. So: "about 17 seconds, sometimes more".

NumPy did it in **1.14 s**: about **15 times** faster. Orbit's own `distance_km()`, which was written for one pair per row, gave the same table in 1.06 s when given a column and a row, with no change to its code: every step inside it broadcasts.

**Why only 15 times, when 'Search by meaning in NumPy' saw 5,540?** A vectorized program saves the **interpreter's bookkeeping** (Python checking the type of every number, finding how to multiply it, making a new number object), and nothing else. In the dot products of that page, the real work per number was one multiplication and one addition, and the bookkeeping was almost all of the time. Here, each pair needs two sines, a square root and an arcsine: slow math that is compiled code in both versions (`math.sin` is written in C, like `np.sin`). And NumPy pays a cost of its own: each step goes over all 25 million numbers and writes a new array of 200 MB, more than ten of them in all (a subtraction, a division, a sine, a square, ...). For the straight-line distance of part 6, with only a subtraction, a multiplication and an addition per pair, the gap grows: 8.5 s for the loops against 0.1 to 0.3 s.

### 4. The broadcasting rule, step by step

**Broadcasting** is NumPy's rule for combining (adding, subtracting, multiplying, comparing) arrays of different shapes. 'Search by meaning in NumPy' gave its short form. Here it is in full, as three steps, with the shapes of part 3, (5000, 1) and (1, 5000):

1. **Line the shapes up from the right**, like numbers in a sum at school.
2. **Where one shape is shorter, put sizes of 1 on its left** until both have the same length.
3. **Compare the sizes in each place.** They must be equal, or one of them must be 1; otherwise NumPy stops with an error. The result takes the larger size. A size of 1 is **reused** for every position of the other size, as if the array were copied that many times, but no copy is made.

```
phi2 - phi1:      (1, 5000)        a row
                  (5000, 1)        a column
step 3, place 1:  1 and 5000   ->  5000   (the row is reused for each of the 5,000 rows)
step 3, place 2:  5000 and 1   ->  5000   (the column is reused for each of the 5,000 columns)
result:           (5000, 5000)     every place minus every place
```

**A small picture with real numbers.** The latitudes of São Paulo, Rio de Janeiro and Porto Alegre as a column, the last two as a row; the result is a table of 3 × 2 differences:

```
column (3, 1)     row (1, 2)            column - row, shape (3, 2)
  -23.55          [-22.91  -30.03]      [[ -0.64   6.48]
  -22.91                                 [  0.00   7.12]
  -30.03                                 [ -7.12   0.00]]
```

Row i, column j is "column number i minus row number j": −23.55 − (−22.91) = −0.64. Think of a multiplication table at school: the numbers 1 to 10 down the side, 1 to 10 along the top, and every cell is "side times top". Nobody writes the side ten times; you reuse it for every column. That is broadcasting.

**Four more cases, each worked through the steps:**

| Shapes | Step 1 and 2 | Step 3 | Result |
|---|---|---|---|
| (5000, 1, 2) and (1, 5000, 2) | already the same length | 5000 & 1 → 5000; 1 & 5000 → 5000; 2 & 2 → 2 | (5000, 5000, 2): every point minus every point, 2 numbers each |
| (4, 3) and (3,) | (4, 3) and (1, 3) | 4 & 1 → 4; 3 & 3 → 3 | (4, 3): the row is subtracted from each of the 4 rows |
| (3, 1) and (4,) | (3, 1) and (1, 4) | 3 & 1 → 3; 1 & 4 → 4 | (3, 4) |
| (5000,) and (3,) | already the same length | 5000 & 3: not equal, neither is 1 | **error**: `operands could not be broadcast together` |

`broadcast_shape()` in the finished module writes these three steps in nine lines of Python, and the test checks it against NumPy's own `np.broadcast_shapes()`. You write the heart of it in the practice.

**The silent trap: a row and a column.** An error is a friend: it stops you. The dangerous case is the one that works. A model's predictions often come out as a column, shape (n, 1), while the true answers are a plain list, shape (n,). Take three answers that are exactly right: `y_true = [1, 2, 3]` and `y_pred` the same numbers as a column. By the rule, (3,) and (3, 1) become (1, 3) and (3, 1), and the result is (3, 3): every true answer minus every prediction, not each minus its own.

```
y_true - y_pred, shape (3, 3)       the mean of its squares: 12 / 9 = 1.33, not 0
[[ 0.  1.  2.]
 [-1.  0.  1.]
 [-2. -1.  0.]]
```

No error, a wrong number, and a training run that "does not learn". The fix is to make the shapes match on purpose (`y_pred.ravel()` or `y_pred[:, 0]` gives (3,)) and to check shapes with `assert y_true.shape == y_pred.shape` before such a line.

**How "reused without copying" works** is part 8: NumPy marks the stretched direction with a step of 0 bytes, so it reads the same numbers again.

### 5. Axis: which way a sum goes

An **axis** is one direction of an array: in a table, **axis 0** goes down the rows, **axis 1** across the columns. Functions like `sum`, `mean`, `min` and `argmin` take `axis=` and add (or average, ...) **along** that direction, which removes it from the shape.

Our example is the shop's products: a table of shape (32949, 4), one row per product (the 32,949 of 32,951 products that have all four numbers) and four columns: weight in grams, length, height and width in centimetres.

- `table.mean(axis=0)` goes **down** each column: four numbers, shape (4,). The average product weighs **2,276.5 g** and measures 30.8 × 16.9 × 23.2 cm.
- `table.mean(axis=1)` goes **across** each row: one number per product, shape (32949,). For the first product: (300 + 20 + 16 + 16) ÷ 4 = 88. It mixes grams and centimetres, so it means nothing: the shape alone does not tell you whether an axis makes sense; the meaning of the columns does.

A way to remember it: think of a class's marks, one row per pupil, one column per subject. The average of each subject (one number per column) is `axis=0`: you go down the rows. The average of each pupil (one number per row) is `axis=1`: you go across the columns. The axis you name is the one that disappears.

**keepdims=True** keeps the direction that was summed away as a size of 1. `table.mean(axis=0)` has shape (4,); with `keepdims=True` it has shape (1, 4): a row. This matters for broadcasting. **Centering the columns**, subtracting from each column its own mean so that every column has mean 0, is the first step of many methods (it is what the `StandardScaler` of 'The first model, end to end' does before it divides by the spread):

> centered = X − mean of X over axis 0

Read it as: "from every number of the table, subtract the mean of its own column". In NumPy: `X - X.mean(axis=0, keepdims=True)`, shapes (32949, 4) − (1, 4) → (32949, 4): the row of four means is reused for each of the 32,949 rows. **A worked example** with a small table of two rows, [[1, 10], [3, 30]]: the column means are 2 and 20; the centered table is [[1 − 2, 10 − 20], [3 − 2, 30 − 20]] = [[−1, −10], [1, 10]], and each column now adds up to 0. On the real products the first row, [300, 20, 16, 16], became [−1,976.5, −10.8, −0.9, −7.2], and the new column means were about 10⁻¹³ (a decimal point followed by twelve zeros and then a digit): zero, up to rounding.

Here the mean over axis 0 works without `keepdims` too, because (4,) lines up with (32949, 4) from the right. The mean over **axis 1** does not: subtracting each row's mean needs shape (32949, 1), and the (32949,) you get without `keepdims` fails (or, on a square table, silently subtracts the wrong numbers). Always writing `keepdims=True` makes the intent visible.

**Axes on Tomás's table.** With D of shape (5000, 5000) (and the diagonal set to infinity, so that an area is not its own neighbour), each question is one line:

- `D.min(axis=1)`: the distance from each area to its nearest other area. Median **1.8 km**, largest **324.3 km** (an area far from all the others we picked).
- `(D < 50).sum(axis=1)`: the comparison gives a table of True and False, and a sum counts True as 1: how many other areas lie within 50 km. Median **35**, most **1,203**, fewest **0**.
- `np.unravel_index(D.argmax(), D.shape)`: the row and column of the largest distance: the two areas **4,066 km** apart. (4 pairs of different areas have exactly the same mean position, distance 0: the shop's data gives some areas the same coordinates.)

### 6. Every distance in a flat space: three ways and a trick

On a flat map (part 2) a place is a point with two numbers, x and y in km, and the distance between two points is the straight line, the **Euclidean distance** from 'Embeddings: meaning as numbers': √((x₁ − x₂)² + (y₁ − y₂)²). Its square, without the root, is the **squared distance**. For a table A of n points and a table B of m points, each with d numbers (here d = 2), there are three ways to get every squared distance:

**1. Loops:** for each point of A, for each point of B, for each of the d numbers, add the squared difference. 85 ms for 500 × 500 points; 8.5 s predicted for 5,000 × 5,000.

**2. One broadcast subtraction:** `A[:, None, :] - B[None, :, :]`. The shapes (n, 1, d) and (1, m, d) give (n, m, d): every point minus every point, d differences each. Square, then add along axis 2 (the d numbers):

```python
differences = A[:, None, :] - B[None, :, :]  # (n, 1, d) - (1, m, d) -> (n, m, d)
squared = np.sum(differences**2, axis=2)  # add the d squares of each pair: (n, m)
```

This is the line that `euclidean_matrix()` of 'Embeddings: meaning as numbers' already used without explaining it. Its cost is the array in the middle: n × m × d numbers. For 5,000 points of 2 numbers that is 5,000 × 5,000 × 2 × 8 bytes = 400 MB, before the answer itself.

**3. The trick.** You met this formula in 'Search by meaning in NumPy', for one question against many vectors:

> |a − b|² = |a|² + |b|² − 2 (a · b)

Read it as: "the squared distance between a and b is the squared length of a, plus the squared length of b, minus two times their dot product". It is the school rule (x − y)² = x² + y² − 2xy, applied to each of the d numbers and added up. **A worked example:** a = (3, 4), b = (6, 8). Directly: (3 − 6)² + (4 − 8)² = 9 + 16 = 25. By the formula: |a|² = 9 + 16 = 25, |b|² = 36 + 64 = 100, a · b = 18 + 32 = 50, so 25 + 100 − 2 × 50 = **25**. The same.

For all pairs at once, each piece becomes an array, and broadcasting adds them:

```python
sq_a = np.sum(A * A, axis=1, keepdims=True)  # (n, 1): |a_i|² for every row, as a column
sq_b = np.sum(B * B, axis=1)[None, :]  # (1, m): |b_j|² for every row, as a row
squared = np.maximum(sq_a + sq_b - 2 * (A @ B.T), 0)  # (n, 1) + (1, m) - (n, m) -> (n, m)
```

`A @ B.T` is one matrix multiplication: shape (n, d) times (d, m) gives (n, m), every dot product at once ('Matrices: tables that transform'), and matrix multiplication is the operation that computers are best at. No array of shape (n, m, d) is ever made.

**Three ways rounding breaks the trick.** A computer keeps a float64 number with about 16 correct digits, a **float32** number (half the memory) with about 7. The trick subtracts big numbers that are almost equal, and the difference keeps only the digits that were not rounded away:

- **The diagonal is not 0.** A point's distance to itself came out as up to **0.00012 km** instead of 0 (compared with scikit-learn, a well-known machine learning library that has this function ready-made): our squared lengths are up to about 60 million km², and keeping 16 digits of such a number leaves a rounding of up to about 0.00000001 km², whose square root is 0.0001 km. scikit-learn sets the diagonal to exactly 0 when it compares a table with itself; our `pairwise_distances()` does the same.
- **Negative squared distances.** Two points very close together can come out slightly below 0 instead of a tiny positive number, and the square root of a negative number is NaN (not a number). `np.maximum(..., 0)` clips them to 0. The test of the finished version builds 500 random points around 100,000 km from the centre and checks that the unclipped formula really does go below 0 there.
- **float32 makes it useless here.** With 7 digits, the rounding of squared lengths of millions of km² is a few km², as big as the squared distance between neighbouring areas. On our 5,000 places the trick in float32 was off by up to **3.26 km**, and the nearest other area changed for **1,703** of the 5,000. SciPy's `cdist` (SciPy is a Python library of scientific tools built on NumPy), which subtracts first and squares after, was off by only 0.0005 km on the same float32 points. scikit-learn knows this: given float32 points, it computes the trick in float64, block by block (its source code says so: "To minimize precision issues with float32").

**What each way cost** on our 5,000 flat points (practice step 3; median of the medians of three runs; the peak is the most memory the way needed at one moment, measured with `tracemalloc`, Python's tool that counts the memory of its objects):

| Way | Time | Peak memory |
|---|---|---|
| Two loops (predicted from 500 points) | 8.5 s | |
| One broadcast subtraction, (n, m, d) | 1,015 ms | 1,000 MB |
| The trick, all at once | 422 ms | 400 MB |
| The trick in blocks of 1,024 rows (our `pairwise_distances()`) | 283 ms | 282 MB |
| scikit-learn `pairwise_distances` | 270 ms | 200 MB |
| SciPy `cdist` | 106 ms | (not measured) |

How to read it:

- **The trick beats the big subtraction** 2.4 times, and needs 2.5 times less memory.
- **Blocks beat all at once.** Working on 1,024 rows at a time makes the arrays in between small (1,024 × 5,000 numbers, 41 MB), so they fit better in the processor's fast memory and new memory is asked from the system less often. scikit-learn goes further: it adds `|a|²` and `|b|²` **into** the answer's own array with `+=`, so it needs no memory beyond the answer (200 MB).
- **SciPy's `cdist` is the fastest**, because it is a loop written in C: one pass, no array in between at all. Broadcasting is the fastest way to write it with NumPy alone; a loop compiled to machine code can still beat it. That is a good thing to say in an interview.

**Memory of the answer.** 5,000 × 5,000 numbers × 8 bytes (float64) = 200,000,000 bytes = **200 MB** (MB here is a million bytes). In float32 it would be 100 MB, with the precision problems above. Read the formula as "rows times columns times bytes per number". Because D[i, j] = D[j, i], half of it repeats: keeping only the 12,497,500 pairs above the diagonal would take 100 MB (SciPy's `pdist` returns exactly that). The table grows with n²: at 50,000 places it would be 20 GB. That is where you stop computing all pairs and use an index that finds only the nearest ones ('How vector indexes work').

**The haversine version needs memory too.** `haversine_matrix()` peaked at **800 MB** for its 200 MB answer: four arrays of 25 million numbers alive at the same moment. The two loops, for comparison, keep every distance as a Python number object in a list: 41 MB for 1,000 places, so about 1 GB for 5,000, five times the NumPy answer.

### 7. Views and copies: two arrays, one piece of memory

A **view** is a second array that uses the **same memory** as the first, with another shape or another start. A **copy** has memory of its own. NumPy makes views whenever it can, because they cost nothing: no number is copied.

- **Views:** slices with `:` (`table[:2]`, `table[:, 0]`), the transpose `table.T`, most `reshape` calls, `ravel()` when the array is laid out in one piece, `np.broadcast_to()` (which gives a view you may not write into).
- **Copies:** indexing with a list or array of positions (**fancy indexing**: `table[[0, 1]]`), indexing with True and False (`table[table > 0]`), every arithmetic result (`table - 1`), `flatten()`, and `.copy()`.
- **To check:** `np.shares_memory(a, b)` answers True when the two arrays share memory. On the first three real products: `sizes[:2]` True, `sizes[[0, 1]]` False, `sizes[:2].copy()` False.

**The trap, with real numbers.** The first three products of the shop:

```
sizes = [[ 300.   20.   16.   16.]      weight g, length, height, width cm
         [1225.   55.   10.   26.]
         [ 300.   45.   15.   35.]]
```

A helper centers "the first two products", the way part 5 does, but in place:

```python
top = sizes[:2]  # a slice: a view of rows 0 and 1, not a copy
top -= top.mean(axis=0)  # -= writes the result into top's memory, which is sizes' memory
```

Afterwards `sizes[0]` is **[−462.5, −17.5, 3, −5]**: the caller's table changed, and nothing said so. (The means of the two rows are 762.5, 37.5, 13 and 21; 300 − 762.5 = −462.5.) Two things made it happen: the slice is a view, and `-=` writes **into** the array on its left. `top = top - top.mean(axis=0)` would have made a new array and left `sizes` alone. The rules:

- A function never changes an array it was given, unless its name says so (`center_in_place`). Return a new array: `return table - table.mean(axis=0, keepdims=True)`, as our `center_columns()` does. The gym test hands it a slice and checks that the original stays as it was.
- When you need an independent piece, write `.copy()`.
- `b = a` is not even a copy or a view: it is a second name for the very same array.

**The opposite trap: a small view keeps a big array alive.** `first = D[:10]` holds 10 rows, but as a view it keeps the whole 200 MB of D in memory as long as `first` exists. `first = D[:10].copy()` keeps 400 KB and lets the 200 MB go.

**When writing in place is right:** when the array is yours and big. scikit-learn's `+=` into its own answer (part 6) saved 200 MB of memory. In-place work is a tool for memory; done on someone else's array, it is a bug.

### 8. Memory layout: rows one after another

Memory is one long line of bytes, numbered 0, 1, 2, ... A table has to be laid into that line somehow. NumPy's default is **row by row**: row 0, then row 1, then row 2, like the lines of a book. This is called **C order** (after the C language) or **row-major order**; the other way, column by column, is **Fortran order** (after the Fortran language) or column-major. A table whose numbers lie in one unbroken piece in C order is **C-contiguous**.

**Strides** say how many bytes to jump to move one step along each axis. Tomás's table D has shape (5000, 5000) of 8-byte numbers, and `D.strides` is **(40000, 8)**: to go one row down, jump 40,000 bytes (5,000 numbers × 8 bytes, a whole row); to go one column right, jump 8 bytes (the next number). This is how a view can be free:

- `D.T` has strides **(8, 40000)**: the same memory, read the other way. No number moves, but the transpose is no longer C-contiguous (`D.T.flags['C_CONTIGUOUS']` is False).
- `np.broadcast_to(D[0], (5000, 5000)).strides` is **(0, 8)**: a step of **0 bytes** down the rows, so every row reads the same 5,000 numbers. This is how broadcasting "reuses without copying" (part 4).

**Why it matters for speed.** The processor never reads one number from memory; it reads a **cache line**, 64 bytes at a time (on our Xeon E5-2698 v4), into its small fast memory, the **cache**. Along a row, those 64 bytes are 8 neighbouring numbers, all used. Down a column, the next number is 40,000 bytes away, so each cache line brings 1 useful number and 7 wasted ones. Measured on D (practice step 3, medians):

| What | Time |
|---|---|
| Sum each row, one row at a time (`D[i].sum()` for every i) | 21.6 ms |
| Sum each column, one column at a time (`D[:, j].sum()` for every j) | **92.7 ms** |
| `D.sum(axis=1)` (NumPy picks the order) | 16.0 ms |
| `D.sum(axis=0)` (NumPy picks the order) | 18.7 ms |
| `np.ascontiguousarray(D.T)`: a real copy of the transpose, laid out in C order | 142.8 ms |

Reading column by column was **4.3 times slower** than row by row, for exactly the same numbers. When you let NumPy do the whole sum, it walks the memory in a good order by itself, and both axes take about the same time. The lesson: loop over the first axis (rows) of a C-ordered table, or better, give the whole job to NumPy with `axis=`. And a transpose is free until something needs it laid out in order: then the copy costs 143 ms here.

### Key terms

| Term | Meaning |
|---|---|
| **Vectorization** | Doing one operation on a whole array at once in compiled code, instead of a Python loop over its numbers |
| **Broadcasting** | NumPy's rule for combining arrays of different shapes: line the shapes up from the right; sizes must be equal or 1; a size of 1 is reused without copying |
| **Pairwise distance** | The distance between every pair: row i, column j of the table is the distance from point i to point j |
| **Axis** | One direction of an array: axis 0 down the rows, axis 1 across the columns; `sum(axis=0)` adds down each column and removes the rows |
| **keepdims** | `keepdims=True` keeps a summed direction as a size of 1, so the result still lines up with the table: (n, d) gives (1, d) |
| **Centering** | Subtracting from each column its own mean, so that every column has mean 0 |
| **Haversine formula** | The distance between two places along the surface of a ball, from their latitudes and longitudes |
| **Equirectangular approximation** | A flat map in km: y = R × latitude, x = R × longitude × cos(middle latitude); good near the middle, wrong far from it |
| **The distance trick** | \|a − b\|² = \|a\|² + \|b\|² − 2 a · b: every squared distance from one matrix product and two lists of squared lengths |
| **float32 / float64** | Numbers stored in 4 bytes with about 7 correct digits / in 8 bytes with about 16 |
| **View** | An array that shares the memory of another one (slices, `.T`, most reshapes); writing into it changes the original |
| **Copy** | An array with memory of its own (`.copy()`, fancy indexing, arithmetic results) |
| **Fancy indexing** | Picking elements with a list or array of positions, such as `a[[0, 2]]`; it always makes a copy |
| **Memory layout** | How the numbers of a table are laid into the one long line of memory |
| **C order (row-major)** | The layout row after row, NumPy's default; Fortran order (column-major) is column after column |
| **C-contiguous** | Laid out in C order in one unbroken piece of memory |
| **Strides** | How many bytes to jump for one step along each axis: (40000, 8) for a 5,000 × 5,000 float64 table |
| **Cache line** | The 64 bytes the processor reads from memory at once; reading neighbours uses all of them |

### Common mistakes

- Measuring distances on latitude and longitude as if they were x and y. A degree of longitude was 111.0 km in the north of Brazil and 94.1 km in the south; the nearest neighbour changed for 133 of 5,000 areas.
- Subtracting a column from a list, (n,) − (n, 1), and getting an (n, n) table without any error. Check shapes before computing a loss.
- Forgetting `keepdims=True` when the summed axis is not the first: the row means (n,) do not line up with an (n, d) table.
- Expecting every vectorization to be thousands of times faster. With heavy math per element (sine, arcsine) it was 15 times; with a subtraction and a product it was 30 to 80 times.
- Broadcasting a big (n, m, d) difference when the trick needs only (n, m): 1,000 MB against 400 MB here, and 2.4 times slower.
- Using the trick without clipping at 0 (square roots of negative numbers give NaN), without setting the diagonal to 0, or in float32 (errors of 3 km here).
- Writing `x -= mean` on an array that came from the caller, or on a slice of it: the caller's numbers change.
- Believing `b = a` makes a copy. It is a second name for the same array.
- Keeping a small slice of a huge array around: the whole array stays in memory.
- Looping over the columns of a C-ordered table: 4.3 times slower than over its rows.
- Computing all pairs when the table cannot fit: 5,000 places need 200 MB, 50,000 need 20 GB.

### Read more

- NumPy's guides: [*Broadcasting*](https://numpy.org/doc/stable/user/basics.broadcasting.html) (the rule, with pictures), [*Copies and views*](https://numpy.org/doc/stable/user/basics.copies.html), and [*The N-dimensional array*](https://numpy.org/doc/stable/reference/arrays.ndarray.html) (strides and memory layout).
- scikit-learn, [`sklearn.metrics.pairwise_distances`](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise_distances.html) and [`haversine_distances`](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise.haversine_distances.html): the references our tests compare with.
- SciPy, [`scipy.spatial.distance.cdist`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.distance.cdist.html): the compiled loop that won the race.
- Wikipedia, [*Haversine formula*](https://en.wikipedia.org/wiki/Haversine_formula): the formula, and how far a ball is from the real shape of the Earth.
- The paper of this phase: Charles Harris and others, [*Array programming with NumPy*](https://arxiv.org/abs/2006.10256) (Nature, 2020; the link is the free copy on arXiv, an open archive of scientific papers). Its first figure shows shapes, strides, views and broadcasting in one picture.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Step 3 reads the shop's database: `docker compose -f infra/docker-compose.yml ps` should show `orbit-postgres` as `healthy`. **Nothing in this practice changes the database**: the script only reads.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/051-broadcasting-math-without-loops/`](../../gym/051-broadcasting-math-without-loops/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/numbers/broadcasting.py`](../../src/scratch/numbers/broadcasting.py) (`src/scratch/` is the project's library of ideas built by hand).

### 1. Fill the four gaps (5 min)

Open [`gym/051-broadcasting-math-without-loops/task.py`](../../gym/051-broadcasting-math-without-loops/task.py). Its top explains every word. `sq_dists_loop()` (the slow way, with loops) and `main()` are ready. Four places are marked `# YOUR CODE`:

1. **`broadcast_shape(shape_a, shape_b)`**: step 3 of the **broadcasting** rule (NumPy's rule for combining arrays of different shapes, theory part 4). Steps 1 and 2 are done for you: both shapes already have the same length. For each pair of sizes x and y: equal or y is 1 → x; x is 1 → y; otherwise raise `ValueError`. About 6 lines.
2. **`sq_dists_broadcast(a, b)`**: every squared distance with one broadcast subtraction, `a[:, None, :] - b[None, :, :]`, then the squares added along axis 2 (theory part 6, way 2). One or two lines.
3. **`sq_dists_dot(a, b)`**: the same with the trick |a − b|² = |a|² + |b|² − 2 a · b: a column of squared lengths, a row of squared lengths, the matrix product, and the clip at 0 (theory part 6, way 3). About 4 lines.
4. **`center_columns(table)`**: every column minus its own mean, as a new table (theory part 5), without `-=`, because the table may be a **view** (an array sharing the caller's memory, theory part 7). One line.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/051-broadcasting-math-without-loops
```

Before you write anything: `13 failed, 4 passed`. The four that pass do so by luck: the empty answers are fast and leave the caller's table alone. Two tests give your loop-free functions 2,000 × 2,000 points and fail if they need a second or more (the loops need about 8 seconds). One test gives `sq_dists_dot()` points far from zero, where the unclipped trick goes below 0. Another hands `center_columns()` a slice and checks that the original did not change. When you see `17 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Race your functions (1 min)

```bash
uv run python gym/051-broadcasting-math-without-loops/task.py
```

It prints your functions on the page's small examples, then times the three ways on 1,000 made-up points (always the same ones: seed 51) against themselves, a million pairs. What we got with the solution, in three runs:

```
broadcast_shape((5000, 1), (1, 5000)) = (5000, 5000)
broadcast_shape((4, 3), (3,))         = (4, 3)
squared distances of [[0, 0], [3, 4]] = [[0.0, 25.0], [25.0, 0.0]] (page: 25)
center_columns([[1, 10], [3, 30]])    = [[-1.0, -10.0], [1.0, 10.0]]
     loops:    1984.6 ms for 1,000,000 pairs
 broadcast:      43.0 ms for 1,000,000 pairs
     trick:      13.2 ms for 1,000,000 pairs
```

(The three runs gave 1,935 to 2,157 ms for the loops, 43.0 to 43.2 ms for the broadcast and 13.2 to 19.7 ms for the trick; each is a single timing, so expect your numbers to move.) These loops are slower than those of the finished version, because they read each number out of a NumPy array one at a time, which costs more than reading a Python list.

### 3. The real 5,000 places (3 min)

[`measure_pairs.py`](../../labs/051-broadcasting-math-without-loops/measure_pairs.py) uses the finished code of `src/scratch/numbers/`, so it works before you fill your gaps. Open it while it runs: its top lists the eight parts and explains every word. Without `--full` it takes one to two minutes, depending on how busy the server is; `--full` also runs the two loops on all 5,000 places, once, which adds about 20 seconds:

```bash
uv run python labs/051-broadcasting-math-without-loops/measure_pairs.py --full
```

What it printed on our server in one run, shortened (the tables of the theory give the medians of three such runs):

```
1. The places
   geolocation: 1,000,163 rows; 42 outside Brazil's box, left out
   zip code areas (mean position of their rows): 19,010; picked: 5,000 (seed 51)

2. Degrees are not kilometres
   one degree of longitude at   2.99 (north):  111.0 km
   one degree of longitude at -32.18 (south):   94.1 km
   nearest other area, by degrees vs by haversine: the same for 4,867 of 5,000
   flat map in km against haversine (pairs > 50 km): median error 0.55%, largest 11.1%

3. Haversine for all pairs: two Python loops against broadcasting (medians)
   loops, 2,000 places ( 4,000,000 pairs):   2,615.6 ms
   exponent from 1,000 to 2,000 places: k = 2.05; best line through 3 sizes: k = 2.05
   loops, 5,000 places predicted as 6.25 x the time of 2,000: 16.3 s (the best line: 17.0 s)
   loops, 5,000 places measured once: 17.1 s
   broadcasting, 5,000 places (25,000,000 pairs): 1,134.8 ms
   Orbit's distance_km() given (5000, 1) and (1, 5000): shape (5000, 5000), 1,060.0 ms, largest difference 0.00e+00 km

4. Straight-line distance for all pairs, on the flat map in km (medians)
   the trick, one matrix product            426.1 ms   largest difference from scikit-learn 1.2e-04 km
   ours in blocks of 1,024 rows             281.5 ms   largest difference from scikit-learn 7.3e-08 km
   SciPy cdist                              105.5 ms   largest difference from scikit-learn 6.7e-08 km
   the trick in float32: largest error 3.26 km; nearest other area the same as in float64 for 3,297 of 5,000

5. Memory
   the answer, 5,000 x 5,000 float64: 200.0 MB (float32: 100.0 MB)
   peak, one broadcast subtraction (n, m, d)    1,000.0 MB
   peak, ours in blocks of 1,024 rows             282.0 MB

8. Views, copies and the memory layout
   after top -= top.mean(axis=0), sizes[0] is [-462.5  -17.5    3.    -5. ]  <- the original changed
   strides of the 5,000 x 5,000 table: (40000, 8); of its transpose: (8, 40000)
   sum each row, one by one:    21.6 ms
   sum each column, one by one: 92.7 ms
```

What to look at:

- **Part 2:** the units. Degrees changed the nearest neighbour of 133 areas; the flat map of 67. That is why the answer for Tomás uses the haversine distance.
- **Part 3:** the exponent of the loops is close to 2, the prediction from 2,000 places lands close to the measured time, and NumPy is about 15 times faster. The largest difference between the loops and NumPy was 10⁻¹² km: the same numbers.
- **Part 4:** "the trick, one matrix product" differs from scikit-learn by 0.00012 km: that is its diagonal, which is not exactly 0 (theory part 6). Our blocks set it to 0, like scikit-learn.
- **Part 8:** the slice changed the original, and the column-by-column loop is four times slower than the row-by-row one.

We ran the script six times. Across them, the loops on all 5,000 places took 17.1 to 18.0 s five times and 23.1 s once; the medians of the other timings moved by a few percent. A seventh run, while many other programs kept the server busy, gave times up to twice as long (the column sums 186 ms instead of 93 ms), but the same ratios between the ways: when you compare, compare runs made at the same moment.

### 4. The tests of the finished version (1 min)

```bash
uv run pytest tests/test_scratch_numbers_broadcasting.py
```

[`tests/test_scratch_numbers_broadcasting.py`](../../tests/test_scratch_numbers_broadcasting.py) gives the same input to our functions and to the references, the well-known libraries that do the same jobs (**SciPy**, a library of scientific tools built on NumPy, and **scikit-learn**, a machine learning library): our `broadcast_shape()` must agree with **`numpy.broadcast_shapes`**, also on the shapes it refuses; the three squared distances with **SciPy's `cdist`**; `pairwise_distances()` with **scikit-learn's `pairwise_distances`**, in blocks of any size; `haversine_matrix()` and `haversine_loop()` with **scikit-learn's `haversine_distances`** (which works on a ball of radius 1, so we multiply by 6,371 km) and with Orbit's own `distance_km()`; and `center_columns()` with **scikit-learn's `StandardScaler(with_std=False)`**, while leaving the caller's table alone. No test needs the database. On our server: `23 passed` in about 1.2 seconds.

### What you built

- The broadcasting rule, every squared distance with broadcasting and with the trick, and centering without touching the caller's table, written by you: [`gym/051-broadcasting-math-without-loops/task.py`](../../gym/051-broadcasting-math-without-loops/task.py)
- The finished version in the library of ideas built by hand: `broadcast_shape()`, the three squared distances, `pairwise_distances()` in blocks, `haversine_loop()` and `haversine_matrix()`, and `center_columns()` in [`src/scratch/numbers/broadcasting.py`](../../src/scratch/numbers/broadcasting.py)
- Tests against NumPy, SciPy, scikit-learn and Orbit's `distance_km()`: [`tests/test_scratch_numbers_broadcasting.py`](../../tests/test_scratch_numbers_broadcasting.py)
- A script that measures units, speed, memory, axes, views and the memory layout on the real shop: [`labs/051-broadcasting-math-without-loops/measure_pairs.py`](../../labs/051-broadcasting-math-without-loops/measure_pairs.py), with the medians of our runs in [`results.md`](../../labs/051-broadcasting-math-without-loops/results.md)
- An answer for Tomás: the distances between 5,000 zip code areas, in real kilometres along the Earth's surface (the haversine distance; degrees and a flat map would change the nearest neighbour of 133 and 67 areas), take 1.1 s with NumPy instead of about 17 s with two loops. The table needs 200 MB (100 MB if only one half is kept), and the work in between peaks at 800 MB. It grows with the square of the areas: all 19,010 areas would need about 2.9 GB, and beyond that a nearest-neighbour index is the right tool.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **broadcasting** is NumPy's rule for combining arrays of different shapes (line the shapes up from the right; sizes must be equal or 1); a **shape** like (5000, 1) means 5,000 rows and 1 column; an **axis** is one direction of an array (0 down the rows, 1 across the columns); a **view** is an array that shares the memory of another.

**1.** What shape does NumPy give to a column of shape (5000, 1) minus a row of shape (1, 5000)?

- A. (5000, 5000)
- B. (5000, 1)
- C. (1, 5000)
- D. An error: the shapes differ

**Your answer:**

**2.** Which of these pairs of shapes makes NumPy stop with an error?

- A. (4, 3) and (3,)
- B. (5000,) and (3,)
- C. (3, 1) and (4,)
- D. (5000, 1, 2) and (1, 5000, 2)

**Your answer:**

**3.** `y_true` has shape (3,) and `y_pred` holds the same three numbers with shape (3, 1). `np.mean((y_true - y_pred) ** 2)` gives 1.33 instead of 0. Why?

- A. Subtracting floats always leaves some rounding
- B. NumPy cannot subtract arrays with different shapes, so it guessed
- C. The mean of squares is never 0
- D. By the broadcasting rule, (3,) and (3, 1) give a (3, 3) table: every true answer minus every prediction, not each minus its own

**Your answer:**

**4.** The products' table has shape (32949, 4): weight, length, height, width. What shape does `table.mean(axis=0)` have, and what is in it?

- A. (32949,): one mean per product
- B. (4,): the mean of each column, such as 2,276.5 g for the weight
- C. (1,): one mean of the whole table
- D. (32949, 4): the table with each number replaced by its mean

**Your answer:**

**5.** After `top = sizes[:2]` and `top -= top.mean(axis=0)`, the first row of `sizes` became [−462.5, −17.5, 3, −5]. Why did `sizes` change?

- A. `-=` always changes every array in the program
- B. The slice `sizes[:2]` is a view of the same memory, and `-=` writes its result into that memory
- C. `mean(axis=0)` changes the array it is called on
- D. NumPy copies slices, and the copy was written back by mistake

**Your answer:**

**6.** On the 5,000 places, the trick |a − b|² = |a|² + |b|² − 2 a · b in float32 was off by up to 3.26 km. Why?

- A. float32 cannot hold numbers above 1,000
- B. The trick is wrong for points on a flat map
- C. The squared lengths are millions of km², float32 keeps about 7 digits, and the rounding left after subtracting them is as big as the squared distance between neighbouring areas
- D. Matrix multiplication in float32 skips half of the numbers

**Your answer:**

**7.** The haversine distances of 5,000 places took about 17 s with two Python loops and 1.14 s with NumPy: 15 times faster, while 'Search by meaning in NumPy' saw 5,540 times for dot products. Why the difference?

- A. Here each pair needs slow math (sine, cosine, arcsine) that is compiled code in both versions, so the saved bookkeeping is a smaller share; and NumPy writes a new array of 200 MB at each step
- B. NumPy cannot vectorize the sine function
- C. The loops ran on the graphics card
- D. The database was slow while the loops ran

**Your answer:**

**8.** The 5,000 × 5,000 float64 table D has `D.strides == (40000, 8)`. What does 40000 mean?

- A. The table holds 40,000 numbers
- B. 40,000 bytes are free after the table
- C. To move one row down, NumPy jumps 40,000 bytes: a whole row of 5,000 numbers of 8 bytes
- D. The table was copied 40,000 times

**Your answer:**

**9.** Summing each column of D one at a time took 92.7 ms; each row one at a time, 21.6 ms. Why?

- A. Columns hold more numbers than rows
- B. NumPy sorts each column before summing it
- C. The column sums were timed with another program running
- D. The rows lie one after another in memory: along a row, each 64-byte cache line brings 8 numbers that are all used; down a column, the next number is 40,000 bytes away, so 7 of every 8 numbers read are wasted

**Your answer:**

**10.** How much memory does the 5,000 × 5,000 table of distances take in float64 (8 bytes per number)?

- A. 200 MB
- B. 400 MB
- C. 1,000 MB
- D. 25 GB

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **NumPy:** the Python library for fast math on tables of numbers (arrays).
- **Vectorize:** replace a Python loop over numbers with one operation on the whole array.
- **Broadcasting:** NumPy's rule for combining arrays of different shapes: sizes are matched from the right, and a size of 1 is reused.
- **View:** an array that shares memory with another; writing into it changes both.

### Coding round (machine learning)

**1. Rewrite this double loop as one NumPy expression: `for i in range(n): for j in range(m): D[i, j] = ((A[i] - B[j]) ** 2).sum()`.**

*Think of a column of points against a row of points, the shapes (n, 1, d) and (1, m, d), and then of the version with a matrix product.*

**2. Explain NumPy's broadcasting rules. What do (3, 1) and (4,) give? And (n,) and (n, 1)?**

*Think of lining the shapes up from the right, sizes equal or 1, and the silent (n, n) table.*

**3. What is the difference between a view and a copy in NumPy? How do you tell, and when does it bite?**

*Think of slicing against fancy indexing, `np.shares_memory`, `-=` on a slice, and a small slice that keeps a big array alive.*

**4. Your vectorized pairwise distance runs out of memory on 100,000 points. What do you do?**

*Think of the size of the answer (n² × 8 bytes), the array in between, the trick, blocks of rows, float32 and its danger, and whether you need all pairs at all.*

**5. Why is vectorized code faster than a Python loop? When is it barely faster?**

*Think of the interpreter's bookkeeping per number, compiled loops, numbers side by side in memory, and the haversine case.*

**6. What do `axis=0`, `axis=1` and `keepdims=True` mean? Center the columns of a matrix, and then the rows.**

*Think of the class's marks table, the axis that disappears, and shapes (1, d) and (n, 1).*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| ML 104 | Vectorize a loop with broadcasting (for example, every pairwise distance). | [Interview questions 1 and 4](#answers-interview-questions), [Theory, parts 3, 4 and 6](#3-vectorization-measured-two-loops-against-numpy), [Practice, steps 1 and 3](#1-fill-the-four-gaps-5-min) |
| ML 468 | NumPy: how broadcasting works, and views against copies. | [Interview questions 2 and 3](#answers-interview-questions), [Theory, parts 4, 7 and 8](#4-the-broadcasting-rule-step-by-step), [Practice, step 3, part 8](#3-the-real-5000-places-3-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 051 | [Broadcasting: math without loops](phase-05-numbers-and-gradients/051-broadcasting-math-without-loops.md) | Scratch | 6/10 | 9/10 | 2027-01-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column). A row there always says what it was compared with; here, broadcasting against two Python loops, and our blocks against scikit-learn:

```
| N | 051 · Broadcasting: math without loops | Haversine distance between every pair of 5,000 zip code areas of the shop (25 million pairs), scratch.numbers.broadcasting, NumPy 2.5 | 1.14 s, peak 800 MB (median of 3 runs) | two Python loops: about 17 s (17.1 to 18.0 s, once per run) | `uv run python labs/051-broadcasting-math-without-loops/measure_pairs.py --full` |
| N | 051 · Broadcasting: math without loops | Straight-line distance between every pair of 5,000 points (flat km), the trick in blocks of 1,024 rows | 283 ms, peak 282 MB | scikit-learn pairwise_distances 270 ms, 200 MB; SciPy cdist 106 ms; one broadcast subtraction 1,015 ms, 1,000 MB | `uv run python labs/051-broadcasting-math-without-loops/measure_pairs.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 051: broadcasting, math without loops"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Search by meaning in NumPy', theory part 4. NumPy does not multiply matrices itself: it calls OpenBLAS, a library of fast linear algebra, which splits the rows over the processor's cores. This iteration's trick for distances turns most of the work into such a matrix product, `A @ B.T`, which is why it is faster than a big broadcast subtraction.
*Why not the others:* A: NumPy runs on the processor; the graphics card needs other libraries. B: NumPy keeps no memory of earlier calls. C: both runs had the same data in memory; only the number of threads changed.

**2. B.** Taught in 'Search by meaning in NumPy', theory part 6. Rows times numbers per row times bytes per number: 1,000,000 × 1,024 × 4 = 4,096,000,000 bytes, about 4.1 GB. This iteration uses the same formula for Tomás's table: 5,000 × 5,000 × 8 = 200 MB.
*Why not the others:* A: that would be 100,000 vectors. C: that would be float64 (8 bytes per number). D: that would be ten million vectors.

**3. A.** Taught in 'Search by meaning in NumPy', theory part 6. A multiplication takes the processor less time than fetching its numbers from main memory, so a big product of simple operations is limited by how many bytes per second memory delivers. This iteration meets the same limit from another side: reading a table down its columns wastes most of what memory delivers, and was 4.3 times slower.
*Why not the others:* B: the processor could do the multiplications faster than the numbers arrive. C: starting a function costs microseconds, not 76 ms. D: the 76 ms was the product alone; the top 5 took 6.6 ms more.

**4. C.** Taught in 'Embeddings: meaning as numbers', theory part 6. The differences are 4 − 1 = 3 and 6 − 2 = 4, so the distance is √(3² + 4²) = √(9 + 16) = √25 = 5. This iteration computes this for every pair of 5,000 points at once.
*Why not the others:* A and B: those are the differences along one direction only. D: 3 + 4 = 7 walks along the two directions one after the other, like streets on a grid; the straight line is shorter.

**5. D.** Taught in 'Embeddings: meaning as numbers', theory part 3. Multiply number by number and add: 1 × 4 + 2 × 5 + 3 × 6 = 4 + 10 + 18 = 32. The trick of this iteration uses the dot product to get distances: |a − b|² = |a|² + |b|² − 2 a · b.
*Why not the others:* A: 6 is 1 + 2 + 3, only the first vector added up. B: 15 is 4 + 5 + 6. C: 21 adds all six numbers; the dot product multiplies first.

**6. A.** Taught in 'How fast is your code?', theory part 4. A fixed cost per call is spread over all the items: over 1,000 orders it hardly shows, over one order it is everything. This iteration sees the opposite side of the same coin: NumPy has a fixed cost per operation too, which is why vectorization pays off on big arrays, not on tiny ones.
*Why not the others:* B: a set lookup does not depend on the position in the list. C: nothing is checked twice. D: the page timed short calls many times per timing precisely so that the clock's precision does not matter.

**7. C.** Taught in 'How fast is your code?', theory part 5. The loops keep a few counters whatever n is: O(1). Sorting makes a sorted copy, and the set holds every id met so far; both grow about ten times for ten times the orders: O(n). This iteration measures the same kind of thing for the distance table: 200 MB for the answer and up to 1,000 MB on the way, growing with n².
*Why not the others:* A: the measurements grow for sorting and the set. B: it is the other way round. D: the loops take O(n²) time, not memory.

**8. B.** Taught in 'How fast is your code?', theory part 4. The processor keeps recently used data in small, fast caches; a big set spills into main memory, which is much slower, so each lookup waits longer. This iteration measures caches directly: reading a table along its rows uses every number of each 64-byte piece the processor fetches, reading down its columns wastes 7 of every 8.
*Why not the others:* A: a set is never sorted. C: Python's set has no such limit; it grows its table as needed. D: reporting a few thousand repeats costs little next to 100,000 lookups.

**9. B.** Taught in 'Look before you model', theory part 6. No delivery inside Brazil is longer than the country is wide, so a distance above 4,000 km means a wrong map point. This iteration finds such points directly: 42 rows of `geolocation` lie outside Brazil's box (in Europe, in Mexico), and they are left out before averaging each area's position.
*Why not the others:* A: Olist's sellers are in Brazil; the positions are wrong, not the shipments. C: the haversine formula works for any distance on a ball, up to half the way round. D: the other distances are plausible kilometres; only a few points are off.

**10. D.** Taught in 'Meet the data: load the shop into Postgres', practice step 2. Every row of `orders` must pass two checks: its `order_id` must not exist yet (the primary key) and its `customer_id` must exist in `customers` (the foreign key). `geolocation` has no keys at all, because the same zip code area appears again and again, which is why this iteration averages it per area first.
*Why not the others:* A: all tables live on the same disk. B: the time follows the bytes and the checks, not the number of columns. C: the order of loading follows the foreign keys, not the alphabet, and it does not slow anything down.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Line the shapes up: (5000, 1) and (1, 5000). In the first place, 5000 and 1 give 5000 (the row is reused for every row); in the second, 1 and 5000 give 5000 (the column is reused for every column). The result is every place minus every place, the table of theory part 4.
*Why not the others:* B and C: the result always takes the larger size in each place. D: the shapes differ, but in each place one size is 1, which is allowed.

**2. B.** Both have one size, 5000 and 3: not equal, and neither is 1, so NumPy stops: `operands could not be broadcast together`. A, C and D work, as the table of theory part 4 shows.
*Why not the others:* A: (3,) becomes (1, 3) and lines up with (4, 3). C: (4,) becomes (1, 4), and (3, 1) with (1, 4) gives (3, 4). D: every place has equal sizes or a 1: (5000, 5000, 2).

**3. D.** (3,) becomes (1, 3), and with (3, 1) the result is (3, 3): the true answer j minus the prediction i, for every i and j. Six of the nine differences are not 0, and the mean of their squares is 12 ÷ 9 = 1.33. Check shapes before computing a loss, and turn the column into a list (`y_pred.ravel()`).
*Why not the others:* A: 1 − 1 is exactly 0; rounding does not make 1.33. B: NumPy did not guess; it followed the rule, which is why there was no error. C: when each prediction equals its answer, the mean of squares is 0.

**4. B.** `axis=0` goes down the rows, so it removes them and leaves one number per column: four means, 2,276.5 g, 30.8, 16.9 and 23.2 cm. The axis you name is the one that disappears.
*Why not the others:* A: that is `axis=1`, one mean per product, which here mixes grams and centimetres. C: that is `mean()` with no axis (and its shape would be a single number). D: a mean over an axis always removes it, unless `keepdims=True`, which gives (1, 4), still not (32949, 4).

**5. B.** Slicing gives a view: `top` uses the memory of the first two rows of `sizes`. `-=` writes its result into the array on its left, so it wrote into that memory. `top = top - top.mean(axis=0)` would have made a new array and left `sizes` alone; so would a `.copy()` of the slice.
*Why not the others:* A: `-=` changes only the array on its left, and with it every view of the same memory. C: `mean` reads and returns a new array; it never changes its input. D: slices are views, not copies; that is the point.

**6. C.** The trick subtracts two big numbers (|a|² + |b|², millions of km²) from a third (2 a · b) of almost the same size. float32 keeps about 7 correct digits, so each big number is rounded by a few km², as much as the squared distance between two neighbouring areas. The nearest neighbour changed for 1,703 of 5,000 areas. SciPy's `cdist` subtracts the coordinates first and was off by 0.0005 km.
*Why not the others:* A: float32 holds numbers up to about 3.4 × 10³⁸; the problem is the number of digits, not the size. B: the trick is exact in exact arithmetic; float64 agreed with scikit-learn to 10⁻⁷ km. D: matrix multiplication uses every number.

**7. A.** Vectorization saves the interpreter's bookkeeping for every number. For a dot product that bookkeeping is almost all the work; for the haversine formula most of the time is the sine, cosine, square root and arcsine themselves, which are compiled code in Python's `math` module as well. And each NumPy step walks over 25 million numbers and writes a new 200 MB array. For the straight-line distance, with lighter math, the gap was 30 to 80 times.
*Why not the others:* B: `np.sin` works on whole arrays; that is what `haversine_matrix()` uses. C: nothing in this iteration uses the graphics card. D: the database is read once, before any timing.

**8. C.** Strides are the bytes to jump for one step along each axis. A row of D holds 5,000 numbers of 8 bytes, 40,000 bytes, so one step down (axis 0) jumps 40,000 bytes, and one step right (axis 1) jumps 8. The transpose has (8, 40000): the same memory, read the other way.
*Why not the others:* A: D holds 25,000,000 numbers. B: strides say nothing about free memory. D: strides describe how to read memory; nothing is copied.

**9. D.** NumPy stores D row after row (C order). The processor reads memory 64 bytes at a time: along a row, 8 neighbouring numbers, all used; down a column, the next number is 40,000 bytes further, so each read brings 1 useful number and 7 that are thrown away. Same numbers, same sum, 4.3 times the time. `D.sum(axis=0)` lets NumPy pick a good order and took 18.7 ms.
*Why not the others:* A: D is square, 5,000 by 5,000. B: summing does not sort. C: both are medians of 7 timings, in each of three runs, with the same result.

**10. A.** 5,000 × 5,000 × 8 bytes = 200,000,000 bytes = 200 MB. Rows times columns times bytes per number. float32 would halve it, and keeping only one half of the table (it is symmetric) would halve it again.
*Why not the others:* B: that is the broadcast difference (5000, 5000, 2) of the flat points. C: that is the peak of the big broadcast subtraction, five arrays of 200 MB. D: that is 25 million numbers at 1,000 bytes each.

### Answers: interview questions

#### 1. Rewrite this double loop as one NumPy expression: `for i in range(n): for j in range(m): D[i, j] = ((A[i] - B[j]) ** 2).sum()`.

- **One broadcast expression:** `D = ((A[:, None, :] - B[None, :, :]) ** 2).sum(axis=2)`. `A[:, None, :]` has shape (n, 1, d), `B[None, :, :]` has (1, m, d); broadcasting gives (n, m, d), every row of A minus every row of B; the squares are added along the last axis, giving (n, m).
- **Its cost:** a temporary array of n × m × d numbers. For 5,000 points of 2 numbers that was 400 MB, and a peak of 1,000 MB.
- **The better version:** `D = np.maximum((A**2).sum(1)[:, None] + (B**2).sum(1)[None, :] - 2 * A @ B.T, 0)`, from |a − b|² = |a|² + |b|² − 2 a · b. One matrix product, no (n, m, d) array: 422 ms against 1,015 ms, and 400 MB against 1,000 MB. Clip at 0 against rounding; set the diagonal to 0 if A is B; keep float64.
- **Check it:** compare with the loop on a small input (`np.allclose`), and with `scipy.spatial.distance.cdist(A, B, "sqeuclidean")`.
- **Say the numbers:** on 5,000 points, the loops would take about 8.5 s; the trick in blocks 283 ms; SciPy's compiled `cdist` 106 ms.

#### 2. Explain NumPy's broadcasting rules. What do (3, 1) and (4,) give? And (n,) and (n, 1)?

- **The rule:** line the shapes up from the right; put 1s on the left of the shorter one; in each place the sizes must be equal or one must be 1 (else an error); the result takes the larger size, and the size of 1 is reused without copying (its stride is 0).
- **(3, 1) and (4,):** (3, 1) and (1, 4) → (3, 4): a column against a row, every pair.
- **(n,) and (n, 1):** (1, n) and (n, 1) → (n, n). No error, and almost always a bug: for example, a loss computed between true answers (n,) and predictions (n, 1) compares every answer with every prediction. Our three exact predictions gave a mean squared error of 1.33 instead of 0. Guard with `assert a.shape == b.shape`.
- **Useful patterns:** `x[:, None]` (column), `x[None, :]` (row), `keepdims=True` to keep a reduced axis as size 1.

#### 3. What is the difference between a view and a copy in NumPy? How do you tell, and when does it bite?

- **View:** a new array object over the same memory, with its own shape, start and strides: basic slices, `.T`, most `reshape` and `ravel` calls, `broadcast_to`. Free to make.
- **Copy:** new memory: fancy indexing (`a[[0, 2]]`), boolean masks, arithmetic results, `flatten()`, `.copy()`.
- **How to tell:** `np.shares_memory(a, b)`, or `b.base is a`.
- **When it bites:** writing into a view changes the original. On the shop's first three products, `top = sizes[:2]; top -= top.mean(axis=0)` changed `sizes[0]` to [−462.5, −17.5, 3, −5]. In-place operators (`-=`, `out=`) write into the left array; `top = top - m` does not. A function should not change its inputs: return a new array, or call `.copy()` first.
- **The other direction:** a small view keeps its whole base array alive in memory; `.copy()` the small piece if the big array should be freed.
- **Bonus:** `b = a` is neither: it is the same array under two names.

#### 4. Your vectorized pairwise distance runs out of memory on 100,000 points. What do you do?

- **Size it first:** the answer alone is n² × 8 bytes: 100,000² × 8 = 80 GB in float64. For 5,000 points it was 200 MB, and the work in between peaked at 400 to 1,000 MB depending on the method.
- **Remove the big temporary:** use the trick (a matrix product) instead of the (n, m, d) difference.
- **Work in blocks:** compute 1,024 rows at a time and use each block at once (keep the nearest k, count within a radius, write to disk); then only block × m numbers live at once. Our blocks needed 282 MB for a 200 MB answer, and were faster too (283 ms against 422 ms).
- **Smaller numbers, carefully:** float32 halves the memory, but the trick in float32 was off by 3.26 km on our places; upcast each block to float64 (what scikit-learn does) or use a subtract-first method.
- **Ask whether all pairs are needed:** a symmetric table needs only one half (SciPy's `pdist`); most questions need only the nearest neighbours, which an index (a tree, or an approximate index) finds without the n² table.

#### 5. Why is vectorized code faster than a Python loop? When is it barely faster?

- **Faster because:** the Python interpreter pays bookkeeping for every number (type checks, finding the operation, making a new object of 24 bytes); NumPy runs one compiled loop over a typed block of memory, uses instructions that work on several numbers at once, and hands matrix products to a multi-threaded library. Dot products: 5,540 times faster ('Search by meaning in NumPy').
- **Barely faster when:** each element needs heavy math that is compiled in both versions (`math.sin` is C too): the haversine distances were only 15 times faster (17 s against 1.14 s). Also when NumPy makes many big temporary arrays, each a full pass over memory.
- **Faster still:** a compiled loop with no temporaries (SciPy's `cdist`, 106 ms against our 283 ms), or a library that does the job in one call.

#### 6. What do `axis=0`, `axis=1` and `keepdims=True` mean? Center the columns of a matrix, and then the rows.

- **axis:** the direction a reduction goes along, which then disappears from the shape. For a table (n, d): `sum(axis=0)` adds down the rows, one result per column, shape (d,); `sum(axis=1)` adds across the columns, one result per row, shape (n,).
- **keepdims=True:** keeps the reduced direction as size 1: (1, d) or (n, 1), so the result broadcasts back against the table.
- **Center the columns:** `X - X.mean(axis=0, keepdims=True)`: (n, d) − (1, d). On the shop's products, the column means became about 10⁻¹³.
- **Center the rows:** `X - X.mean(axis=1, keepdims=True)`: (n, d) − (n, 1). Without `keepdims` the means have shape (n,), which fails against (n, d), or, on a square table, silently subtracts the wrong numbers.
- **Do not change the input:** return the new array; `X -= ...` would change the caller's table.

### Answers: practice

The four gaps of `gym/051-broadcasting-math-without-loops/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `broadcast_shape()`, inside the loop over the pairs of sizes (remove the `pass`):

```python
        if x == y or y == 1:
            result.append(x)  # equal sizes, or b's size 1 is reused along a's size
        elif x == 1:
            result.append(y)  # a's size 1 is reused along b's size
        else:
            raise ValueError(f"shapes {shape_a} and {shape_b} do not broadcast")
```

Step 3 of the rule, place by place. Steps 1 and 2 (lining up from the right, the 1s on the left) were done before the loop. The finished version in [`src/scratch/numbers/broadcasting.py`](../../src/scratch/numbers/broadcasting.py) does the same for any number of shapes: in each place, all sizes that are not 1 must be the same.

**Gap 2**, in `sq_dists_broadcast()`, instead of the `return np.zeros(...)` line:

```python
    differences = a[:, None, :] - b[None, :, :]  # (n, 1, d) - (1, m, d) -> (n, m, d)
    return np.sum(differences**2, axis=2)  # add the d squares of each pair: (n, m)
```

`None` in the brackets adds a direction of size 1. In one line: `return ((a[:, None, :] - b[None, :, :]) ** 2).sum(axis=2)`.

**Gap 3**, in `sq_dists_dot()`, instead of the `return np.zeros(...)` line:

```python
    sq_a = np.sum(a * a, axis=1, keepdims=True)  # (n, 1): a column
    sq_b = np.sum(b * b, axis=1)[None, :]  # (1, m): a row
    return np.maximum(sq_a + sq_b - 2.0 * (a @ b.T), 0.0)  # (n, 1) + (1, m) - (n, m)
```

Broadcasting adds a column, a row and a table into one (n, m) table. Without `np.maximum`, the test with points far from zero finds negative squared distances, the rounding of theory part 6.

**Gap 4**, in `center_columns()`, instead of `return table`:

```python
    return table - table.mean(axis=0, keepdims=True)  # (n, d) - (1, d): a new array
```

The subtraction makes a new array, so the caller's table stays as it was. `table -= table.mean(axis=0)` passes the centering test and fails the other one: the test hands the function a slice, a view of its own array, and `-=` writes through it.

---

<!-- nav:start -->
**Previous:** [050 · Matrices: tables that transform](050-matrices-tables-that-transform.md) · **Next:** [052 · Drill: running totals](052-drill-running-totals.md) · [Phase 05: Numbers, vectors and gradients](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 3 iterations)
<!-- nav:end -->
