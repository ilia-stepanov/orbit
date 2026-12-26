# 049 · Vectors: lists of numbers with a direction

`ML` · `Scratch` · [Phase 05: Numbers, vectors and gradients](README.md) · 30 minutes

**Goal:** write every product of Orbit's shop as a list of three numbers, its length, height and width, and do with these lists the math that every model of the course is made of. Measure how big a list is in three ways, what the dot product of two lists means as a picture, and the angle between two lists in degrees. Then find the ten products most like one product, first with a Python loop and then in one line of NumPy, and see on real data that "alike" can mean two different things: the same proportions, or the same size.

**You will learn:** what a vector, its dimension and its direction are; what a NumPy array is and why it is fast; three norms (the L1 norm, the usual length or L2 norm, and the max norm), each with its formula read out loud and its meaning for a box; the Euclidean and the Manhattan distance; the dot product as a shadow, and what its sign says; the angle between two vectors in degrees, and the rounding trap that comes with it; why cosine similarity finds products of the same proportions and Euclidean distance products of the same size; the top k with a loop, with `np.argsort` and with `np.argpartition`, timed; and what ties do to a top k.

**Words you need first:**

- **Python list and function:** a list is an ordered row of values, `[30, 10, 27]`; a function is a named piece of code that takes inputs and returns an answer, `def total(numbers): ...`.
- **NumPy:** the Python library for fast math on lists and tables of numbers. Part 2 of the theory explains what it adds.
- **The shop database:** Orbit's shop is the real Brazilian marketplace data of Olist, loaded into PostgreSQL (a database) in the database `orbit`. Its table `products` has one row per product, with the columns `product_length_cm`, `product_height_cm` and `product_width_cm`: the size of the product's package in centimetres.
- **Big O:** how the work of a program grows with the size of its input: O(n) grows in step with n, O(n log n) a little faster ('How fast is your code?'). **Median:** the middle value after sorting several timings, which one slow timing does not move.
- If you did 'Embeddings: meaning as numbers', you have already written the dot product, the length and cosine similarity for two vectors. This page does not need that page, but it reuses its code (part 10 of the theory says why).

> **From Priya, head of the shop:** Many sellers ship a small product in a box far too big for it, and pay for the air. I want a "products like this one" list for any product, so that we can show a seller what box other sellers use for something like theirs. My team cannot agree what "like this one" means: one side says the same shape, the other the same size. Show me both on our own products, and tell me whether this is fast enough to run for every product in the shop.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Write the L1 norm, the angle and the top k (loop and one line), run them on the shop's products, time five ways | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Five are about the dot product, the length, the distance and normalization of 'Embeddings: meaning as numbers', which this page takes from two vectors to whole tables of them. Two are about timing code properly ('How fast is your code?'), because this page times a loop against NumPy, and one is about the two pointers of 'Drill: two numbers that add up'. Two come from further back: NULL in SQL, and what to do with a missing value. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 049` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **vector** is an ordered list of numbers, such as (3, 4); a vector's **length** is the square root of the sum of its numbers squared; **NULL** is the database's mark for "no value here".

**1.** *(review: 'Embeddings: meaning as numbers')* The **dot product** of two vectors multiplies them position by position and adds the products up. What is the dot product of (1, 2, 2) and (3, 0, 4)?

- A. 3
- B. 5
- C. 8
- D. 11

**Your answer:**

**2.** *(review: 'Embeddings: meaning as numbers')* What is the length of the vector (1, 2, 2)?

- A. 3
- B. 5
- C. 9
- D. 25

**Your answer:**

**3.** *(review: 'Embeddings: meaning as numbers')* The vector b is made twice as long: every number of b is multiplied by 2. What happens to its dot product with another vector a, and to its **cosine similarity** with a (the dot product divided by both lengths)?

- A. Both double
- B. Both stay the same
- C. The dot product stays the same and the cosine similarity doubles
- D. The dot product doubles and the cosine similarity stays the same

**Your answer:**

**4.** *(review: 'Embeddings: meaning as numbers')* What is the **Euclidean distance** (the straight-line distance between the tips of two vectors) between (2, 1) and (5, 5)?

- A. 3
- B. 5
- C. 7
- D. 25

**Your answer:**

**5.** *(review: 'Embeddings: meaning as numbers')* To **normalize** a vector is to divide it by its length. What does the course's `normalize()` do with the zero vector (0, 0, 0), and why?

- A. It returns (1, 1, 1), so that the result has a length
- B. It returns the zero vector unchanged, because it has length 0 and no direction, and dividing by 0 is not allowed
- C. It returns (0.577, 0.577, 0.577), the unit vector that points equally along every axis
- D. It stops the program with an error, as scikit-learn does

**Your answer:**

**6.** *(review: 'How fast is your code?')* A function is timed five times: 3.1, 3.0, 9.8, 3.2 and 3.1 ms. Which number does the course report?

- A. 3.1 ms, the median: the middle value after sorting, which the one slow timing of 9.8 ms does not move
- B. 4.44 ms, the mean (the average) of the five
- C. 6.4 ms, the middle of the range between the fastest and the slowest
- D. 9.8 ms, the slowest, to be on the safe side

**Your answer:**

**7.** *(review: 'How fast is your code?')* `time_call()` (the course's timer) switches Python's **garbage collector** off while it times. Why?

- A. To make the function use less memory
- B. The garbage collector (the part of Python that now and then stops the program to free objects that point at each other) may pause inside one timing and not in another, which adds noise; Python's `timeit` does the same
- C. Because code timed with the garbage collector on gives wrong answers
- D. Because timed code is not allowed to create new objects

**Your answer:**

**8.** *(review: 'Drill: two numbers that add up')* On the sorted list `[1, 4, 9, 12]`, two pointers look for the sum of two numbers closest to 15: start with the smallest and the largest, move the left one when the sum is too small and the right one when it is too big, and remember the best sum. What do they return?

- A. 13
- B. 15
- C. 16
- D. 21

**Your answer:**

**9.** *(review: 'NULL: the value that is not there')* Two products have no sizes: their `product_length_cm` is NULL. What happens to them in `SELECT count(*) FROM products WHERE product_length_cm > 0`?

- A. They are not counted: `NULL > 0` is not true but unknown, and `WHERE` keeps only the rows where the condition is true
- B. They are counted, because NULL counts as 0 and 0 is not a size
- C. The query stops with an error
- D. They are counted twice

**Your answer:**

**10.** *(review: 'Look before you model')* Two products of the shop have no weight. Why is filling these holes with 0 a trap?

- A. Databases cannot store the number 0 in a column of weights
- B. A 0 makes the table larger
- C. A weight of 0 says "a parcel that weighs nothing", which is a false fact, not a blank
- D. The model would refuse to train on a column that contains 0

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a vector is, how big it is, what the dot product and the angle mean, and how to find the rows of a table most like one row. Every formula is read out loud and worked through with small numbers first, then with the shop's products. All the numbers about products and speed come from two commands, shown in the practice.

### 1. A vector: a list of numbers about a thing

A product of the shop has a package of some size. Product `3fd04b23…` (a piece of furniture decoration; Olist's ids are 32 characters long, so we show the first 8) is 30 cm long, 10 cm high and 27 cm wide. Write the three numbers in a fixed order and you have a **vector**:

> p = (30, 10, 27)

Read it as "p is the vector thirty, ten, twenty-seven". A vector is an **ordered list of numbers** that describes one thing. "Ordered" matters: (30, 10, 27) is a flat box, (10, 30, 27) a tall one. The **dimension** of a vector is how many numbers it has: 3 here. Almost anything can be written this way:

- a **customer**: (orders placed, money spent, days since the last order), dimension 3;
- a **day of the shop**: (orders, revenue, late deliveries, reviews), dimension 4;
- a **text**: the 1,024 numbers that an embedding model gives it ('Embeddings: meaning as numbers'), dimension 1,024.

The math of this page works the same for 3 numbers or 1,024: every formula is a sum over the positions, and only the number of terms changes. We use three because you can picture three.

**A vector as an arrow.** Draw an arrow from the corner of a room (the point (0, 0, 0)) to the point (30, 10, 27): 30 along the floor one way, 27 along the floor the other way, 10 up. Every vector is such an arrow, and an arrow has two things:

- a **length**: how far its tip is from the corner (part 3);
- a **direction**: which way it points.

For a box, the two have a meaning. The **direction is the shape** (the proportions of the sides), and the **length is the size**. The cube (20, 20, 20) and the cube (40, 40, 40) point exactly the same way, along the diagonal of the room; the second arrow is twice as long. Same shape, twice the size. This is the whole idea of the page in one example, and part 7 shows it on the real products.

### 2. NumPy arrays: vectors and tables in Python

A Python list can hold a vector, `[30, 10, 27]`, but Python's lists were not made for math: `[30, 10, 27] * 2` gives `[30, 10, 27, 30, 10, 27]` (the list twice), not the doubled numbers. **NumPy** gives Python a new kind of list made for math, the **NumPy array**:

```python
import numpy as np

p = np.array([30.0, 10.0, 27.0])  # one vector: a 1-D array (one row of numbers), shape (3,)
print(p * 2)  # [60. 20. 54.]   every number times 2
print(p + p)  # [60. 20. 54.]   position by position
print(p * p)  # [900. 100. 729.] position by position, not a dot product
print(p.sum())  # 67.0            all numbers added up
```

Three words come with it:

- **Element-wise:** `p * q` and `p + q` work position by position, the first number with the first number, and so on. That is the "multiply" step of the dot product; the "add up" step is `.sum()`.
- **Shape:** how many numbers in each direction. One vector of 3 numbers has shape `(3,)`. A **table** of vectors, one per row, is a 2-D array: our 32,949 products with three sizes each have shape `(32949, 3)`. Tables of numbers are called **matrices**, and 'Matrices: tables that transform' is the next iteration about them.
- **dtype:** the kind of number every cell holds. `float64` (a decimal number in 8 bytes) is NumPy's usual one. Our table of products takes 32,949 × 3 × 8 = 790,776 bytes, about 0.8 MB.

**Why an array is fast.** A NumPy array keeps its numbers side by side in one block of memory, all of the same kind, like eggs in a carton. When you write `p * 2`, one loop written in C (a fast, compiled language) runs over the block. A Python list keeps addresses of separate number objects, and a Python loop pays, for every single number, the work of looking up what the object is and how to multiply it. On 10,000 vectors of 1,024 numbers, 'Search by meaning in NumPy' measured a pure Python loop at 421 ms and NumPy at 0.076 ms. Part 8 measures it again on the products. Writing math on whole arrays instead of loops is called **vectorization**; 'Broadcasting: math without loops' is the iteration about it.

### 3. How big is a vector? Three norms

A **norm** is a way to measure how big a vector is: one number, 0 for the zero vector and positive for every other. There are several norms, and for a box each one is a real measurement.

**The usual length, or L2 norm.** Written |p| or ‖p‖₂:

> |p| = √(p₁² + p₂² + … + pₙ²)

Read it as "the length of p is the square root of the sum of its numbers squared". p₁ is the first number of p, pₙ the last, and n the dimension. It is Pythagoras' rule, once for the floor and once for the height. **Worked example:** |(30, 10, 27)| = √(900 + 100 + 729) = √1,729 ≈ **41.6 cm**. For a box, this is the **diagonal**: the straight line from one corner to the opposite corner, the longest stick that fits inside. ("L2" comes from the squares, the power 2.)

**The L1 norm.** Written ‖p‖₁:

> ‖p‖₁ = |p₁| + |p₂| + … + |pₙ|

Read it as "the L1 norm of p is the sum of the sizes of its numbers". The bars around one number, |p₁|, mean its **absolute value**: the number without its minus sign, so |−4| = 4. **Worked example:** ‖(30, 10, 27)‖₁ = 30 + 10 + 27 = **67 cm**, the sum of the three sides. For (3, −4) it is 3 + 4 = 7. Its other name is the **Manhattan norm**: a taxi in a city of square blocks cannot drive along the diagonal, it drives 3 blocks east and 4 blocks south, 7 blocks in all.

**The max norm, or L∞ norm** (read "L infinity"):

> ‖p‖∞ = the largest of |p₁|, |p₂|, …, |pₙ|

Read it as "the max norm of p is the size of its largest number". **Worked example:** ‖(30, 10, 27)‖∞ = **30 cm**, the longest side. It answers "does it fit into a cube-shaped box of 35 cm?": it does when its longest side is at most 35 cm.

**One family.** All three are the **Lp norm** with a different p:

> ‖p‖ₚ = (|p₁|ᵖ + |p₂|ᵖ + … + |pₙ|ᵖ)^(1/p)

Read it as "raise the size of every number to the power p, add them up, and take the p-th root". p = 1 gives the L1 norm, p = 2 the length; the bigger p gets, the more the largest number decides, until at "p = infinity" only the largest counts. For (3, 4): p = 1 gives 7, p = 2 gives 5, p = ∞ gives 4. That order holds for every vector: **max norm ≤ L2 norm ≤ L1 norm**, because a straight line is never longer than the taxi's way and never shorter than the longest single step. Our box: 30 ≤ 41.6 ≤ 67.

Over all 32,949 products with sizes (practice, step 3):

| Norm | Meaning for a box | Smallest | Median | Largest |
|---|---|---|---|---|
| L1 | sum of the three sides | 20 cm | 62 cm | 234 cm |
| L2 | the diagonal | 11.7 cm | 37.9 cm | 152 cm |
| max | the longest side | 8 cm | 28 cm | 118 cm |

`np.linalg.norm(p, ord=1)`, `np.linalg.norm(p)` and `np.linalg.norm(p, ord=np.inf)` are NumPy's versions; our tests compare with them. Later in the course the L1 and L2 norms come back as penalties that keep a model's numbers small ('Regularization: L1 and L2').

### 4. Distances: the norm of a difference

How far apart are two products? Subtract them position by position, then measure the difference with a norm.

**The Euclidean distance** (named after Euclid, the Greek who wrote down school geometry) uses the length:

> d(a, b) = |a − b| = √((a₁ − b₁)² + … + (aₙ − bₙ)²)

Read it as "the distance between a and b is the length of a minus b: the square root of the sum of the squared differences". **Worked example:** our box a = (30, 10, 27) and the box b = (31, 11, 26): the differences are −1, −1 and 1, so d = √(1 + 1 + 1) = √3 ≈ **1.73 cm**.

**The Manhattan distance** uses the L1 norm:

> m(a, b) = |a₁ − b₁| + |a₂ − b₂| + … + |aₙ − bₙ|

Read it as "add up how far apart the two are along each axis". The same two boxes: 1 + 1 + 1 = **3 cm**. For (1, 2) and (4, 6): Euclidean √(9 + 16) = 5, Manhattan 3 + 4 = 7.

For both, **0 means the same point, and smaller means closer**. A similarity (part 6) is the other way round: bigger means closer. Mixing the two up, and sorting the wrong way, is a classic bug.

### 5. What the dot product means: a shadow

The **dot product** of two vectors of the same dimension multiplies them position by position and adds up:

> a · b = a₁ × b₁ + a₂ × b₂ + … + aₙ × bₙ

Read it as "a dot b is the first number of a times the first of b, plus the second times the second, and so on". **Worked example:** our box (30, 10, 27) and the box (90, 30, 80): 30 × 90 + 10 × 30 + 27 × 80 = 2,700 + 300 + 2,160 = **5,160**.

That is the arithmetic. What does the number mean? Geometry gives a second formula for the same number:

> a · b = |a| × |b| × cos θ

Read it as "a dot b is the length of a, times the length of b, times the cosine of the angle between them". θ (the Greek letter theta) is the angle between the two arrows, and cos θ is its **cosine**, from school trigonometry: 1 at 0 degrees, 0 at 90 degrees, −1 at 180 degrees.

**The shadow.** Hold the arrow b in the sun, with the light falling straight down onto the line of a. Its shadow on that line is |b| × cos θ long. So the dot product is "the length of a, times how long b's shadow on a is". When a has length 1, the dot product **is** the length of the shadow: how much of b points along a's direction. This shadow has a name, the **scalar projection** of b on a:

> shadow of b on a = a · b ÷ |a|

**Worked example:** b = (3, 4) and a = (1, 0), the floor. (3, 4) · (1, 0) = 3 × 1 + 4 × 0 = 3, and |a| = 1: the shadow of the arrow (3, 4) on the floor is **3** long: its tip stands 3 along the floor (and 4 up). With a = (10, 0) instead: 30 ÷ 10 = 3 again. Only a's direction matters for the shadow. And the shadow of the box (90, 30, 80) on the direction of our box: 5,160 ÷ 41.58 ≈ 124.09, almost its whole length of 124.10, because the two arrows point almost the same way.

**The sign says the angle**, because lengths are never negative:

| Dot product | cos θ | Angle | Picture |
|---|---|---|---|
| positive | above 0 | less than 90° | b points partly along a |
| 0 | 0 | exactly 90° | b stands at a right angle to a: no shadow |
| negative | below 0 | more than 90° | b points partly against a: the shadow falls behind |

(1, 0) · (0, 5) = 0: a right angle. (1, 2) · (−2, −4) = −2 − 8 = −10: opposite directions.

This is why the dot product is everywhere in machine learning. A model that scores a customer by "0.5 × orders + 0.02 × money spent − 0.1 × days away" computes the dot product of the customer's vector with a vector of **weights** (the numbers a model learns), the subject of 'Lines and curves: linear models by hand'. Attention inside a language model compares a query with a key by their dot product.

### 6. The angle, in degrees

Put the two formulas of part 5 side by side and divide: that gives **cosine similarity**, the cosine of the angle between two vectors:

> cos θ = (a · b) ÷ (|a| × |b|)

Read it as "the cosine of the angle is the dot product divided by both lengths". Dividing by the lengths takes the sizes out, so only the directions are left: the answer is 1 for the same direction, 0 for a right angle, −1 for opposite directions. To get the angle itself, undo the cosine with the **arccos** (the "angle whose cosine is"):

> θ in degrees = arccos(cos θ) × 180 ÷ π

Read it as "the angle is the arccos of the cosine, turned from radians into degrees". **Radians** are the unit that arccos gives (a full turn is 2π radians, about 6.28; a full turn is also 360 degrees, hence × 180 ÷ π). In Python: `math.degrees(math.acos(c))`.

**Worked example:** a = (3, 4), b = (4, 3). a · b = 12 + 12 = 24; |a| = |b| = 5; cos θ = 24 ÷ 25 = 0.96; arccos(0.96) = 0.2838 radians = **16.26°**.

**Why bother with degrees?** Because cosines near 1 are hard to read. On the products (part 7) the best cosines were 0.999982, 0.999981 and 0.999974. As angles: **0.35°, 0.35° and 0.42°**. The angle spreads out what the cosine squeezes together near 1, and a person can picture "a third of a degree".

**Every angle between products is at most 90°.** A size is never negative, so every product's arrow points into the same corner of the room, and two such arrows can never be more than a right angle apart: every cosine is between 0 and 1. From our box to the other 32,948 products, the angles went from 0.35° to 65.7°, with a median of 14.2°. (Embeddings have negative numbers too, which is why their cosines can be below 0.)

**Two traps.**

- **Rounding can push a cosine above 1.** A computer keeps about 16 significant digits of a decimal number. The cosine of (1, 1, 1) and (2, 2, 2), two arrows pointing exactly the same way, came out as **1.0000000000000002**, and `math.acos` refuses any number above 1 ("math domain error"; NumPy's `np.arccos` returns `nan`, "not a number"). The fix is to **clip** the cosine into [−1, 1] first: `max(-1.0, min(1.0, c))` or `np.clip(c, -1, 1)`. Near 1, arccos is also touchy: for (20, 20, 20) and (40, 40, 40) the cosine came out as 0.9999999999999998 and the angle as 0.0000012° instead of 0. Compare such angles with a small tolerance, never with `==`.
- **The zero vector has no angle.** (0, 0, 0) points nowhere. The course's `cosine_similarity()` returns 0 for it, as scikit-learn does, and arccos(0) is 90°: a made-up right angle. Our `angle_degrees()` raises an error instead.

### 7. Shape or size? Cosine and Euclidean on the shop's products

Priya's team argued whether "a product like this one" means the same shape or the same size. With vectors, the two sides are two measures:

- **Cosine similarity** looks only at the direction, so it finds the **same proportions, whatever the size**.
- **Euclidean distance** looks at where the tip of the arrow is, so it finds the **same size** (and, for nearly the same size, also nearly the same shape).

Our box (30, 10, 27). Its ten nearest products by each measure, from all 32,949 products with sizes (practice, step 3; "angle" is the angle to our box, "distance" the Euclidean distance):

| | By cosine (same proportions) | angle | distance | | By Euclidean distance (same size) | angle | distance |
|---|---|---|---|---|---|---|---|
| 1 | 45 × 15 × 41 | 0.35° | 21.1 cm | | 30 × 10 × 26 | 1.06° | 1.0 cm |
| 2 | 45 × 15 × 40 | 0.35° | 20.5 cm | | 30 × 10 × 28 | 1.03° | 1.0 cm |
| 3 | 18 × 6 × 16 | 0.35° | 16.8 cm | | 30 × 9 × 27 | 1.35° | 1.0 cm |
| 4 | 90 × 30 × 80 | 0.35° | 82.5 cm | | 30 × 10 × 28 | 1.03° | 1.0 cm |
| 5 | 18 × 6 × 16 | 0.35° | 16.8 cm | | 30 × 9 × 28 | 1.85° | 1.4 cm |
| 6 | 45 × 15 × 40 | 0.35° | 20.5 cm | | 30 × 11 × 26 | 1.88° | 1.4 cm |
| 7 | 18 × 6 × 16 | 0.35° | 16.8 cm | | 31 × 10 × 26 | 1.94° | 1.4 cm |
| 8 | 45 × 15 × 40 | 0.35° | 20.5 cm | | 30 × 9 × 28 | 1.85° | 1.4 cm |
| 9 | 18 × 6 × 16 | 0.35° | 16.8 cm | | 31 × 11 × 26 | 2.33° | 1.7 cm |
| 10 | 43 × 14 × 39 | 0.42° | 18.1 cm | | 31 × 11 × 26 | 2.33° | 1.7 cm |

What to read in it:

- **Cosine found the shape at every size**, from 18 × 6 × 16 (a box a little more than half our size) to 90 × 30 × 80 (about three times our size: three times exactly would be 90 × 30 × 81). Their distances to our box are 16.8 to 82.5 cm, so Euclidean would never call them close.
- **Euclidean found our size**, every box within 1.7 cm on the diagonal. Their angles (1° to 2.3°) are larger than those of the cosine list: one centimetre more or less changes the proportions of a box this small a little.
- **Eight of the cosine list point exactly the same way.** 18 × 6 × 16, 45 × 15 × 40 and 90 × 30 × 80 are 2, 5 and 10 times the box 9 × 3 × 8, so all eight such products have exactly the same cosine with our box, 0.999981221609419. That is a **tie**, and part 9 is about what ties do.
- **For Priya:** the right measure depends on the question. "What box do sellers use for something this size?" is Euclidean. "Which products are built like this one, so the same kind of box, scaled, would fit?" is cosine. The categories in both lists are mixed (bed linen, toys, car parts, perfume): sizes say nothing about what a product is.

Of the 32,951 products, **2 have no sizes** (NULL in all three columns, as 'NULL: the value that is not there' counted). They are not a vector of three numbers, so we leave them out (`WHERE ... IS NOT NULL`). Filling them with 0 would make them the zero vector, which has no direction at all: a false fact, not a blank.

### 8. The ten most similar: a loop, then one line

The task, the bank question of this page: **given a table of vectors and one query vector, find the k rows most similar to the query.** The **query** is the vector we search with; **top k** means the k best rows, best first.

**With a loop.** One row at a time: compute the cosine with the query, remember it with the row number, sort, keep the first k.

```python
scored = []
for i, row in enumerate(table):  # enumerate gives the row number i with each row
    scored.append((cosine_similarity(row, query), i))
scored.sort(key=lambda pair: -pair[0])  # largest cosine first
best = [i for _, i in scored[:k]]
```

It is easy to read and easy to check. It does n Python steps for n rows, and each step pays Python's bookkeeping.

**In one line of NumPy.**

```python
best = np.argsort(-(normalize_rows(table) @ normalize(query)), kind="stable")[:k]
```

Read it from the inside out:

1. `normalize_rows(table)` divides every row by its own length; `normalize(query)` divides the query by its length. Now every arrow has length 1. (Both functions come from 'Embeddings: meaning as numbers'; dividing every row by its own length at once uses broadcasting, the rule of 'Broadcasting: math without loops'.)
2. `@` with a table on the left and a vector on the right takes the dot product of every row with the vector: n numbers, one per row. For arrows of length 1, the dot product **is** the cosine (part 5: |a| × |b| × cos θ with both lengths 1). So this is every cosine at once, computed in C. ('Matrices: tables that transform' explains this product fully.)
3. `np.argsort(x)` returns the **positions** that would sort x from smallest to largest ("arg" means positions, not values): `np.argsort([0.2, 0.9, 0.5])` is `[0, 2, 1]`. We want the largest cosine first, so we sort `-x`.
4. `[:k]` keeps the first k positions: the row numbers of the k best.

**Without sorting everything.** A full sort of n numbers costs O(n log n) steps, and we throw away all but ten. `np.argpartition(x, k - 1)` only moves the positions of the k smallest values to the front, **in no particular order**, in about n steps (a quickselect: split the numbers around one value, then continue only in the half that holds place k). Then we sort only those k:

```python
scores = normalize_rows(table) @ normalize(query)
part = np.argpartition(-scores, k - 1)[:k]  # the k best, in no order: about n steps
best = part[np.argsort(-scores[part], kind="stable")]  # sort only those k
```

**Timed** on all 32,949 products, the ten best by cosine (practice, step 3; each number is the median of 3 to 21 repeats, and the range covers seven runs of the script on our shared server):

| Way | Median time | Range over 7 runs |
|---|---|---|
| Plain Python loop on lists (`math.sqrt`, no NumPy) | 44.9 ms | 44.9 to 96 ms |
| The loop of `scratch`: our `cosine_similarity()` once per row | 333 ms | 321 to 593 ms |
| NumPy, one line with `np.argsort` | 3.29 ms | 3.10 to 3.39 ms |
| NumPy with `np.argpartition` | 1.21 ms | 1.12 to 1.23 ms |
| `top_k()` of `scratch` (argpartition and the care for ties of part 9) | 1.25 ms | 1.16 to 1.26 ms |

What to read in it:

- **NumPy is about 40 times faster than the plain loop** here (37 to 78 times over the runs). With three numbers per row the gap is smaller than the 5,540 times that 'Search by meaning in NumPy' measured for 1,024 numbers per row, because a Python loop over three numbers has less to lose.
- **A loop that calls NumPy for every row is the slowest of all**, 7 times slower than plain Python. Every NumPy call has a fixed cost (checking the inputs, making a new array) of a few microseconds, far more than the work on three numbers. NumPy pays off on whole arrays, not on tiny pieces inside a Python loop.
- **argpartition beat argsort 2.7 times** on 32,949 scores, and more on bigger tables: on one million random scores (made with seed 49) the ten best took **50.7 ms** with a full sort and **7.34 ms** with argpartition (medians; 50.7 to 57.7 and 7.1 to 9.3 ms over the runs).
- **For Priya:** one product's ten neighbours in about a millisecond. All 32,949 products, one after the other, would take about 32,949 × 1.2 ms ≈ 40 seconds: fast enough to compute once a night.

### 9. Ties, and the product itself

Real data has ties, and a top k must decide what to do with them.

**The product itself.** Our box is in the table too, and its cosine with itself is the highest of all (its angle to itself is 0). Leave it out: ask for k + 1 and drop it, or set its score to the worst possible before sorting (`exclude=` in our `top_k()`). Careful with "drop the first": when other rows point exactly the same way, rounding may put one of them before the query itself.

**Ties.** Two rows with exactly the same score are tied, and "the top 10" is then not one answer:

- **In the middle of the list**, ties only change the order. Eight products have exactly the cosine 0.999981221609419 with our box. `np.argsort(..., kind="stable")` keeps tied rows in row order, the order the table came in (here sorted by `product_id`); a **stable** sort is one that keeps equal items in their old order, and Python's `sort` is stable too, so the loop and the one line gave **the same ten rows in the same order**. The default `np.argsort` (without `kind="stable"`) does not promise that. The argpartition version gave **the same ten rows and the same scores, in a different order** among the eight: argpartition returns the k best in no particular order, and the stable sort that follows keeps that order for equal scores.
- **At the edge of the list**, ties change which rows are in. By Euclidean distance, 27 products are exactly √3 ≈ 1.73 cm from our box; places 9 and 10 took two of them and **25 were left out**. Which two is decided by the tie rule, not by the data. If that matters, say how ties are broken (our `top_k()` keeps the lower row first, exactly like a full stable sort), or return every row tied with the k-th.

Ties are common here because sizes are whole centimetres: the 32,949 products have only 10,476 different size vectors, and 588 products share the most common one, 16 × 2 × 11. Embeddings rarely tie, but a top k should still not depend on luck.

### 10. One copy of each function

'Embeddings: meaning as numbers' already wrote `dot()`, `length()`, `normalize()`, `cosine_similarity()` and `euclidean_distance()` in `src/scratch/search/similarity.py`, for embeddings. Should this page write them again, in general form, in `src/scratch/numbers/vectors.py`?

No. The math is the same for an embedding and for a box: a dot product is a dot product. Two copies would drift apart (a fix in one and not the other) and would leave a reader wondering which one is right. So `vectors.py` **imports** the five from `similarity.py`, and a test checks that they are the very same functions. `vectors.py` adds what that page did not need: the L1, max and Lp norms, the Manhattan distance, the angle in degrees, the shadow (scalar projection), the scores of a query against every row with four measures, and the top k by a loop and by NumPy, with the care for ties of part 9. `similarity.py` stays where it is, because the assistant's search code was built on it.

### Key terms

| Term | Meaning |
|---|---|
| **Vector** | An ordered list of numbers that describes one thing, such as a box (30, 10, 27); drawn as an arrow from the point (0, 0, 0) |
| **Dimension** | How many numbers a vector has: 3 for a box, 1,024 for a text embedding |
| **Direction of a vector** | Which way its arrow points; for a box, the proportions of its sides (its shape) |
| **NumPy array** | NumPy's list of numbers, all of one kind, side by side in memory; math on it works element-wise and runs in compiled code |
| **Shape** | How many numbers an array has in each direction: (3,) for one vector, (32949, 3) for a table of 32,949 vectors |
| **Element-wise** | Position by position: the first number with the first number, and so on |
| **Norm** | A measure of how big a vector is: 0 for the zero vector, positive otherwise |
| **L2 norm** | The usual length: the square root of the sum of the numbers squared; for a box, its diagonal |
| **L1 norm** | The sum of the sizes (absolute values) of the numbers; for a box, the sum of its sides; also called the Manhattan norm |
| **Max norm** | The size of the largest number; for a box, its longest side; also called the L∞ norm |
| **Euclidean distance** | The length of the difference of two vectors: the straight line between their tips |
| **Manhattan distance** | The L1 norm of the difference: how far apart along each axis, added up |
| **Dot product** | Multiply two vectors position by position and add up; equals length × length × the cosine of the angle |
| **Scalar projection** | The length of the shadow of one vector on the direction of another: a · b ÷ \|a\| |
| **Cosine similarity** | The dot product divided by both lengths: the cosine of the angle, 1 for the same direction, 0 for a right angle, −1 for opposite |
| **Angle between vectors** | arccos of the cosine similarity, in degrees from 0 to 180 |
| **Top k** | The k rows that score best against a query, best first |
| **np.argsort** | The positions that would sort an array; with kind="stable", equal values keep their order |
| **np.argpartition** | The positions of the k smallest values first, in no particular order, in about n steps |
| **Tie** | Two rows with exactly the same score; a top k must say how it breaks them |
| **Stable sort** | A sort that keeps equal items in the order they came in |

### Common mistakes

- Sorting a distance from largest first, or a similarity from smallest first. A distance is "smaller is closer", a similarity "bigger is closer".
- Calling `math.acos` on a cosine without clipping it into [−1, 1]: the cosine of (1, 1, 1) and (2, 2, 2) came out as 1.0000000000000002, and the call fails.
- Reading cosines near 1 as "all the same". 0.999982 and 0.999974 are 0.35° and 0.42°: turn them into angles to see the difference.
- Treating "the top 10" as one answer when there are ties at the edge: 25 products tied with place 10 by Euclidean distance.
- Using `np.argsort` without `kind="stable"` and expecting ties in row order; or trusting `np.argpartition` to return the k best sorted.
- Forgetting to leave the query out of its own list of neighbours, or dropping "the first row" when another row ties with it.
- Filling missing numbers with 0 before computing directions: a zero vector has no direction, and a size of 0 cm is a false fact.
- Calling NumPy once per row inside a Python loop, and concluding NumPy is slow: on the products that was 7 times slower than plain Python and 270 times slower than one call on the whole table.
- Comparing vectors whose numbers have different units without thinking (centimetres against grams, say): the biggest numbers decide every distance. All three sizes here are in centimetres; 'Linear regression by gradient descent' deals with the other case (feature scaling).

### Read more

- Charles Harris and others, [*Array programming with NumPy*](https://arxiv.org/abs/2006.10256) (Nature, 2020; the link is the free copy on arXiv): the paper of this phase. Figure 1 shows the parts of an array (its block of data, its shape, its dtype) and how vectorized operations work.
- NumPy's [*NumPy: the absolute basics for beginners*](https://numpy.org/doc/stable/user/absolute_beginners.html): arrays, shapes and element-wise math, with pictures.
- NumPy's documentation of [`numpy.argpartition`](https://numpy.org/doc/stable/reference/generated/numpy.argpartition.html) ("the order of all elements in the partitions is undefined") and [`numpy.linalg.norm`](https://numpy.org/doc/stable/reference/generated/numpy.linalg.norm.html) (the `ord` setting picks the norm).
- 3Blue1Brown (Grant Sanderson), [*Dot products and duality*](https://www.3blue1brown.com/lessons/dot-products): the shadow picture of the dot product, animated.
- SciPy's [distance functions](https://docs.scipy.org/doc/scipy/reference/spatial.distance.html): `cityblock` (Manhattan), `euclidean`, `cosine` (which gives 1 minus the cosine similarity), used by our tests.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 read the shop database `orbit` and change nothing in it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/049-vectors-lists-of-numbers-with-a-direction/`](../../gym/049-vectors-lists-of-numbers-with-a-direction/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/numbers/vectors.py`](../../src/scratch/numbers/vectors.py) (`src/scratch/` is the project's library of ideas built by hand, using only NumPy).

### 1. Fill the four gaps (5 min)

Open [`gym/049-vectors-lists-of-numbers-with-a-direction/task.py`](../../gym/049-vectors-lists-of-numbers-with-a-direction/task.py). Its top explains every word. It imports the functions of 'Embeddings: meaning as numbers' under the short name `sim` (so `sim.length(v)` is the length of v, and `sim.cosine_similarity(a, b)` the cosine). Four places are marked `# YOUR CODE`:

1. **`l1_norm(v)`**: one line, the L1 norm of theory part 3: make every number positive (`np.abs`), add them up (`np.sum`), return a `float`.
2. **`angle_degrees(a, b)`**: the cosine from `sim.cosine_similarity`, clipped into [−1, 1], then `math.acos` and `math.degrees` (theory part 6).
3. **`top_k_loop(table, query, k)`**: inside the loop, add the pair (cosine of the row with the query, row number) to `scored`; after the loop, sort `scored` by score, largest first (the return line is given).
4. **`top_k_numpy(table, query, k)`**: the one line of theory part 8.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/049-vectors-lists-of-numbers-with-a-direction
```

Before you write anything, all 14 tests fail. They use the small examples of the theory (the L1 norm of the box is 67, the angle between (3, 4) and (4, 3) is 16.26°, the top 2 of a toy table is `[1, 0]`), check the rounding trap of (1, 1, 1) and (2, 2, 2) and the order of ties, and then compare your functions with NumPy, SciPy (a library of scientific math) and scikit-learn (a machine learning library) on random vectors of 1,024 numbers, the size of a text embedding. When you see `14 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Your functions on the shop's products (1 min)

```bash
uv run python gym/049-vectors-lists-of-numbers-with-a-direction/task.py
uv run python gym/049-vectors-lists-of-numbers-with-a-direction/task.py --real
```

The first command prints your functions on the small examples. The second reads the sizes of all products from the database, skips the 2 without sizes, and finds the ten products with the proportions most like our 30 × 10 × 27 cm box, with your loop and with your one line. What we got:

```
32,949 products; the product: [30, 10, 27] cm
loop and NumPy give the same ten rows: True
   45x15x41 cm   angle 0.35 degrees   bed_bath_table
   45x15x40 cm   angle 0.35 degrees   baby
    18x6x16 cm   angle 0.35 degrees   auto
   90x30x80 cm   angle 0.35 degrees   housewares
   ...
   43x14x39 cm   angle 0.42 degrees   garden_tools
```

The script asks for 11 rows and drops the product itself, which is its own best match.

### 3. Shape against size, and five ways timed (3 min)

```bash
uv run python labs/049-vectors-lists-of-numbers-with-a-direction/products.py
```

[`products.py`](../../labs/049-vectors-lists-of-numbers-with-a-direction/products.py) is the lab script of this page (its top lists what it does). It uses the finished code of `src/scratch/numbers/vectors.py`, and took about 6 seconds on our server. `--product` with the start of any `product_id` (for example `--product 8021eec0`, a flat perfume box of 25 × 6 × 22 cm) runs it for another product. What it printed for ours, shortened (the full output of one run is in [`results.txt`](../../labs/049-vectors-lists-of-numbers-with-a-direction/results.txt)):

```
Products with all three sizes: 32,949 (left out for a missing size: 2)
Different size vectors among them: 10,476

The product: 3fd04b238d42b022434a07519d30a354 (furniture_decor), row 8314
  sizes [length, height, width] = [30, 10, 27] cm
  L1 norm (sum of the sides):   67.0 cm
  L2 norm (the diagonal):       41.6 cm
  max norm (the longest side):  30.0 cm
Angle from the product to every other product: smallest 0.35, median 14.2, largest 65.7 degrees

Top 10 by cosine (same proportions); the loop of scratch gives the same ten rows:
  row  6770   45x15x41 cm  angle  0.35 deg  distance  21.1 cm  cosine 0.999982  bed_bath_table
  row  8372   90x30x80 cm  angle  0.35 deg  distance  82.5 cm  cosine 0.999981  housewares
  ...
Top 10 by euclidean (same size); the loop of scratch gives the same ten rows:
  row 11934   30x10x26 cm  angle  1.06 deg  distance   1.0 cm  cosine 0.999827  telephony
  ...
  products left out with exactly the 10th score: 25

Timing the ten best by cosine among 32,949 products (median of repeats):
  plain loop and argsort, same rows in the same order: True
  argpartition and argsort: same rows True, same order False, same scores in order True
  plain Python loop on lists              44.9 ms   (7 repeats)
  scratch top_k_loop (NumPy per row)       333 ms   (3 repeats)
  NumPy, one line with argsort            3.29 ms   (21 repeats)
  NumPy with argpartition                 1.21 ms   (21 repeats)
  scratch top_k                           1.25 ms   (21 repeats)

One million random scores (seed 49), the ten best (median of 11):
  np.argsort, then the first ten:      50.7 ms
  np.argpartition, then the first ten: 7.34 ms
```

What to look at:

- **The two lists** (theory part 7): cosine finds 18 × 6 × 16 and 90 × 30 × 80, the same shape 17 to 83 cm away; Euclidean finds boxes within 1.7 cm.
- **The ties** (theory part 9): the argpartition line says "same rows, same scores, different order", and the Euclidean list leaves out 25 products tied with place 10.
- **The times** (theory part 8): the one line of NumPy against the loops. Other people share our server, so your numbers will differ; over seven runs the plain loop took 44.9 to 96 ms and the argpartition version 1.12 to 1.23 ms.

### 4. The tests of the finished version (1 min)

```bash
uv run pytest tests/test_scratch_numbers_vectors.py
```

[`tests/test_scratch_numbers_vectors.py`](../../tests/test_scratch_numbers_vectors.py) compares the finished code with NumPy (`np.linalg.norm` for the norms, `np.argsort` for the order), SciPy (`cityblock`, `cosine`) and scikit-learn (`cosine_similarity`, `euclidean_distances`, `manhattan_distances`, and `NearestNeighbors`, its ready-made search for the nearest rows). It also checks the facts of the theory: max norm ≤ L2 norm ≤ L1 norm for every vector, the shadow of (3, 4) on the floor is 3, ties keep the lower row first, `top_k()` and the loop agree with a full stable sort, and the basic functions are the very same objects as in `similarity.py`. On our server: `25 passed` in about 1.5 seconds.

### What you built

- The key lines of vector math, written by you: the L1 norm, the angle in degrees, and the top k by a loop and by one line of NumPy: [`gym/049-vectors-lists-of-numbers-with-a-direction/task.py`](../../gym/049-vectors-lists-of-numbers-with-a-direction/task.py)
- The finished module of the phase's first iteration, which reuses the dot product, the length and cosine similarity of `similarity.py` and adds the norms, the Manhattan distance, the angle, the shadow and a top k that breaks ties the same way every time: [`src/scratch/numbers/vectors.py`](../../src/scratch/numbers/vectors.py), tested against NumPy, SciPy and scikit-learn in [`tests/test_scratch_numbers_vectors.py`](../../tests/test_scratch_numbers_vectors.py)
- A lab script that turns the shop's products into vectors, compares shape with size, and times five ways to the top 10: [`labs/049-vectors-lists-of-numbers-with-a-direction/products.py`](../../labs/049-vectors-lists-of-numbers-with-a-direction/products.py)
- An answer for Priya: "like this one" is two questions. Same size is Euclidean distance (every neighbour of our box within 1.7 cm); same shape is cosine similarity (neighbours from 18 × 6 × 16 to 90 × 30 × 80 cm). One product's ten neighbours take about a millisecond in NumPy, the whole shop about 40 seconds, so a nightly list is easy. Ties are common because sizes are whole centimetres, so the list must say how it breaks them.

## Quiz after

Ten questions about what you did and saw. A few words used in them: a **vector** is an ordered list of numbers, here the length, height and width of a product in cm; a **norm** measures how big a vector is; **cosine similarity** is the dot product of two vectors divided by both their lengths, the cosine of the angle between them; the **top k** are the k rows most like a query. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** For the box 30 × 10 × 27 cm, cosine similarity found 18 × 6 × 16 and 90 × 30 × 80 among its ten nearest; Euclidean distance found 30 × 10 × 26 and 31 × 11 × 26. What is the difference between the two measures?

- A. Cosine similarity finds the same size and Euclidean distance the same shape
- B. They are two ways to compute the same thing, and the lists differ only by rounding
- C. Cosine similarity looks only at the direction, so it finds the same proportions at any size; Euclidean distance looks at where the tip is, so it finds the same size
- D. Cosine similarity finds products of the same category

**Your answer:**

**2.** What is the L1 norm of the box (30, 10, 27)?

- A. 27
- B. 30
- C. 41.6
- D. 67

**Your answer:**

**3.** The three best cosines of the box were 0.999982, 0.999981 and 0.999974. Why did the page also print them as angles?

- A. Angles are more exact than cosines
- B. Cosine similarity cannot be used to sort; angles can
- C. Because the dot product is only defined in degrees
- D. Near 1, cosines squeeze together and are hard to read; as angles (0.35°, 0.35° and 0.42°) the differences become visible

**Your answer:**

**4.** `angle_degrees()` clips the cosine into [−1, 1] before it calls `math.acos`. Why?

- A. To make the function faster
- B. Rounding can make the cosine of two vectors that point the same way a hair above 1 (1.0000000000000002 for (1, 1, 1) and (2, 2, 2)), and `math.acos` refuses numbers above 1
- C. Because cosines of products are always between −1 and 0
- D. To turn radians into degrees

**Your answer:**

**5.** By Euclidean distance, places 9 and 10 of the box's list are at √3 ≈ 1.73 cm, and 25 more products are at exactly the same distance. What does that mean?

- A. The distance was computed wrongly for 25 products
- B. The 25 products are copies of the same product
- C. Which two of the 27 tied products make the list is decided by the rule for ties (here: the lower row number first), not by the data; a list should say how it breaks ties, or return every tied row
- D. Euclidean distance cannot be used on whole centimetres

**Your answer:**

**6.** The argpartition version returned the same ten rows and the same scores as the full sort, but the eight tied rows came in a different order. Why?

- A. `np.argpartition` returns the k best in no particular order; the stable sort that follows keeps that order for equal scores, while the full stable sort keeps row order
- B. `np.argpartition` computes the cosines with less precision
- C. The full sort is wrong and argpartition is right
- D. argpartition always returns rows from last to first

**Your answer:**

**7.** The loop that called our NumPy `cosine_similarity()` once per product took about 333 ms, the plain Python loop on lists 44.9 ms, and one NumPy line on the whole table 1.2 to 3.3 ms. What explains this?

- A. Every NumPy call has a fixed cost of a few microseconds, far more than the work on three numbers; NumPy pays off when one call does the whole table
- B. NumPy is slower than Python for every task
- C. The plain loop skipped half of the products
- D. NumPy used the graphics card only in the one-line version

**Your answer:**

**8.** The dot product of two vectors is negative. What does that tell you?

- A. One of the two vectors has a negative length
- B. The vectors point exactly the same way
- C. The vectors stand at exactly a right angle
- D. The angle between them is more than 90 degrees: one points partly against the other, and the shadow of one falls behind the other

**Your answer:**

**9.** From the box to all other products, the angles went from 0.35° to 65.7°. Why can no two products be more than 90° apart?

- A. Because there are only three sizes
- B. Because the products were sorted by product_id
- C. Every size is positive, so every arrow points into the same corner of the room: the dot product of two products is never negative, so the cosine is between 0 and 1
- D. Because 90° is the largest angle that arccos can return

**Your answer:**

**10.** Two products have no sizes (NULL). Why does the page leave them out instead of filling their sizes with 0?

- A. NumPy cannot store the number 0
- B. (0, 0, 0) is the zero vector: it has no direction, so it has no angle and no meaningful cosine, and a size of 0 cm is a false fact, not a blank
- C. Filling with 0 would make the query slower
- D. The database does not allow 0 in a size column

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Vector:** an ordered list of numbers that describes one thing (a product's sizes, a text's embedding); **norm:** a measure of how big it is.
- **Cosine similarity:** the dot product of two vectors divided by both their lengths; it compares only their directions.
- **Top k:** the k rows of a table that score best against a query vector.

### Coding

**1. Given a table of embeddings, find the k rows most similar to a query.**

*Think of normalizing once, one product for every cosine, a partition instead of a full sort, the zero vector, ties, and the query being in the table itself.*

**2. Write a function that returns the angle between two vectors in degrees.**

*Think of the formula, of the rounding trap near 1, and of the zero vector.*

### Machine learning

**3. What is a norm? Compare the L1 norm, the L2 norm and the max norm.**

*Think of a box: the sum of its sides, its diagonal, its longest side; and of which one grows most with one big number.*

**4. What does the dot product mean geometrically?**

*Think of length × length × cosine, of the shadow, and of what the sign says.*

**5. When would you choose cosine similarity over Euclidean distance, and when not?**

*Think of the products: same shape at any size, against the same size; and of what happens after normalizing.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the question below. Ask yourself it. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| ML 105 | Find the top k rows of a table of embeddings by cosine similarity to a query | [Interview question 1](#answers-interview-questions), [Theory, parts 8 and 9](#8-the-ten-most-similar-a-loop-then-one-line), [Practice, step 1](#1-fill-the-four-gaps-5-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 049 | [Vectors: lists of numbers with a direction](phase-05-numbers-and-gradients/049-vectors-lists-of-numbers-with-a-direction.md) | Scratch | 6/10 | 9/10 | 2027-02-03 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column). A row there always says what it was compared with; here, NumPy against a Python loop:

```
| N | 049 · Vectors: lists of numbers with a direction | Top 10 by cosine similarity among 32,949 products (3 sizes each), NumPy with np.argpartition, median of 21 | 1.21 ms | plain Python loop: 44.9 ms; a loop calling NumPy per row: 333 ms; NumPy with a full argsort: 3.29 ms | `uv run python labs/049-vectors-lists-of-numbers-with-a-direction/products.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 049: vectors, lists of numbers with a direction"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Embeddings: meaning as numbers'. Multiply position by position and add up: 1 × 3 + 2 × 0 + 2 × 4 = 3 + 0 + 8 = **11**. This page reads the same number as a picture: length × length × the cosine of the angle.
*Why not the others:* A: 3 is only the first product, 1 × 3. B: 5 is the sum of the first vector's numbers, 1 + 2 + 2. C: 8 is only the last product, 2 × 4.

**2. A.** Taught in 'Embeddings: meaning as numbers'. √(1² + 2² + 2²) = √(1 + 4 + 4) = √9 = **3**. This page calls it the L2 norm and adds two more norms.
*Why not the others:* B: 5 adds the numbers without squaring them; that is a different norm, the L1 norm of this page. C: 9 forgets the square root. D: 25 squares the sum, 5².

**3. D.** Taught in 'Embeddings: meaning as numbers'. The dot product grows with the lengths (a · 2b = 2 × (a · b)), while cosine similarity divides by the lengths, so the 2 cancels: the direction did not change. On this page the same fact says that a box made twice as big has the same shape.
*Why not the others:* A: the cosine does not depend on length. B: the dot product doubles. C: it is the other way round.

**4. B.** Taught in 'Embeddings: meaning as numbers'. The differences are 5 − 2 = 3 and 5 − 1 = 4, so the distance is √(9 + 16) = √25 = **5**.
*Why not the others:* A: 3 is only the first difference. C: 7 = 3 + 4 adds the differences without squares; this page calls that the Manhattan distance. D: 25 forgets the square root.

**5. B.** Taught in 'Embeddings: meaning as numbers'. The zero vector has length 0 and points nowhere; dividing by 0 is not allowed, so `normalize()` returns it unchanged (a copy), and its cosine with anything is 0, as in scikit-learn. This page adds that it has no angle either.
*Why not the others:* A and C: inventing a direction would make a zero vector look like a real one. D: scikit-learn leaves zero rows as they are; it does not stop.

**6. A.** Taught in 'How fast is your code?'. Sorted, the timings are 3.0, 3.1, 3.1, 3.2, 9.8: the middle one is **3.1 ms**. One timing disturbed by another program on the shared server does not move the median. This page's timings are medians too.
*Why not the others:* B: the mean is pulled up by the one slow timing. C: the middle of the range depends only on the fastest and the slowest, the noisiest two. D: the slowest shows the disturbance, not the code.

**7. B.** Taught in 'How fast is your code?', rule 6 of timing ("time only the thing"). A pause of the garbage collector costs time at a moment nobody chose; landing in one repeat and not in the others, it makes the repeats disagree. `timeit` switches it off by default, and so does `time_call()`, which this page uses for its timings; it switches it back on afterwards.
*Why not the others:* A: the memory of the function is the same; it is only freed later. C: the answers do not change, only the times. D: timed code may create objects; the collector only frees them later.

**8. C.** Taught in 'Drill: two numbers that add up'. 1 + 12 = 13 (2 away, best so far), too small, so left moves; 4 + 12 = 16 (1 away, new best), too big, so right moves; 4 + 9 = 13 (2 away), too small; the pointers meet. The answer is **16**.
*Why not the others:* A: 13 is 2 away; 16 is closer. B: no pair adds up to exactly 15. D: 21 = 9 + 12 is never tried and is 6 away.

**9. A.** Taught in 'NULL: the value that is not there'. A comparison with NULL gives unknown, not true or false, and `WHERE` keeps only true rows, so the 2 products without sizes drop out silently. This page leaves them out on purpose, with `IS NOT NULL`, and says so.
*Why not the others:* B: NULL is not 0; it is "no value". C: a comparison with NULL is allowed; it gives unknown. D: nothing is counted twice.

**10. C.** Taught in 'Look before you model'. A hole means "we do not know"; a 0 claims a fact, a weight of nothing. The same 2 products have no sizes either, and on this page a 0 would turn them into the zero vector, which has no direction.
*Why not the others:* A: 0 is an ordinary number for a database. B: a 0 takes the same space as any other number. D: a model trains on zeros without complaint, which is exactly the danger: it learns from the false fact.

### Answers: quiz after

**1. C.** Cosine similarity divides by both lengths, so only the direction, the proportions of the sides, is left: 18 × 6 × 16 and 90 × 30 × 80 have our box's shape (angle 0.35°) but are 16.8 and 82.5 cm away. Euclidean distance measures the straight line between the tips, so it finds boxes within 1.7 cm, our size.
*Why not the others:* A: it is the other way round. B: the two lists share no product; the measures answer different questions. D: the lists mix bed linen, toys and car parts; sizes say nothing about a category.

**2. D.** The L1 norm adds the sizes of the numbers: 30 + 10 + 27 = **67 cm**, the sum of the three sides.
*Why not the others:* A: 27 is the last number alone. B: 30 is the max norm, the longest side. C: 41.6 is the L2 norm, the diagonal, √1,729.

**3. D.** The cosine changes very slowly near 1 (cos 0° = 1, cos 0.35° = 0.999981), so very different angles get cosines that agree in five digits. arccos spreads them out again: 0.35° and 0.42° are easy to compare.
*Why not the others:* A: the angle carries the same information, and arccos adds rounding near 1. B: sorting by cosine (largest first) gives the same order as sorting by angle (smallest first). C: the dot product needs no angle at all to compute.

**4. B.** A computer keeps about 16 significant digits, and the cosine of (1, 1, 1) and (2, 2, 2) came out as 1.0000000000000002. `math.acos` fails on it ("math domain error"), and `np.arccos` returns `nan`. Clipping turns it into 1.0 and the angle into 0°.
*Why not the others:* A: clipping costs a little, it saves nothing. C: cosines of products are between 0 and 1. D: `math.degrees` turns radians into degrees.

**5. C.** Sizes are whole centimetres, so many products are at exactly the same distance: 27 products differ from our box by one centimetre in each of the three sizes, √3 cm. The list has room for 2 of them; the rule for ties (the lower row first, as a stable sort does) picks them. That is a choice, and a "similar products" list should say it, or show every product tied with the last place.
*Why not the others:* A: √(1 + 1 + 1) is exactly right for each of them. B: they are different products with different ids; 23 of the 27 share the size 31 × 11 × 26, and the others are 31 × 9 × 26, 29 × 11 × 28 and 29 × 11 × 26. D: whole numbers make ties more likely, nothing more.

**6. A.** argpartition promises only that the k best come first; the order inside is undefined (NumPy's documentation says so). After it, `np.argsort(..., kind="stable")` sorts the k by score and keeps tied rows in the order argpartition left them. The full stable sort keeps tied rows in row order. Same rows, same scores, different order among the eight ties; our `top_k()` rebuilds row order to agree with the full sort.
*Why not the others:* B: both use the same cosines; the script checked that the scores match. C: both are right; the order among ties is not defined by the data. D: there is no such rule.

**7. A.** Each call to NumPy checks its inputs and makes new arrays, a few microseconds, while the arithmetic on three numbers takes nanoseconds. 32,949 calls pay that cost 32,949 times. One call on the whole table pays it once, then runs one compiled loop.
*Why not the others:* B: on the whole table NumPy was about 40 times faster than plain Python. C: the script checked that the plain loop returned the same rows as NumPy. D: NumPy runs on the processor; no graphics card was used.

**8. D.** a · b = |a| × |b| × cos θ, and lengths are never negative, so a negative dot product means a negative cosine: θ is more than 90°. (1, 2) · (−2, −4) = −10: opposite directions.
*Why not the others:* A: a length is never negative. B: the same direction gives the largest positive dot product. C: a right angle gives exactly 0.

**9. C.** All three numbers of every product are positive, so every product of two numbers in a dot product is positive, and so is their sum. A positive dot product means a cosine above 0 and an angle below 90°. Embeddings, which have negative numbers, can be more than 90° apart.
*Why not the others:* A: a vector of three numbers can point in any direction if negative numbers are allowed. B: the order of the rows changes no angle. D: arccos returns angles up to 180°.

**10. B.** The zero vector points nowhere: its cosine with anything is undefined (the course's code returns 0, which would look like a right angle of 90°), and `angle_degrees()` refuses it. And a box of 0 cm is not "unknown", it is wrong. Leaving the 2 products out, and saying so, is honest.
*Why not the others:* A: NumPy stores 0 like any number. C: two rows more change nothing in speed. D: the database allows 0; the holes are NULL because the sizes are unknown.

### Answers: interview questions

#### 1. Given a table of embeddings, find the k rows most similar to a query.

```python
import numpy as np


def top_k_cosine(table: np.ndarray, query: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """Rows of `table` (n, d) with the k highest cosine similarities to `query` (d,), best first."""
    norms = np.linalg.norm(table, axis=1, keepdims=True)  # one length per row, shape (n, 1)
    unit = table / np.where(norms == 0, 1.0, norms)  # zero rows stay zero: cosine 0
    q_norm = np.linalg.norm(query)
    if q_norm == 0:
        raise ValueError("the query is the zero vector: it has no direction")
    scores = unit @ (query / q_norm)  # every cosine at once, shape (n,)
    k = min(k, len(scores))
    if k == 0:
        return np.empty(0, dtype=np.int64), np.empty(0)
    part = np.argpartition(-scores, k - 1)[:k]  # the k best, in no order: O(n)
    best = part[np.argsort(-scores[part], kind="stable")]  # sort only those k: O(k log k)
    return best, scores[best]
```

Points to say:

- **Normalize once.** If the table is searched many times, store it normalized (the "index"); then a search is one matrix-vector product, and the dot product is the cosine. Many embedding models already return unit vectors.
- **Cost.** O(n × d) for the scores (n rows of d numbers), O(n) for the partition, O(k log k) for the final sort; a full sort would be O(n log n). Memory O(n) for the scores. On 32,949 rows of 3 numbers: 1.2 ms with argpartition, 3.3 ms with a full argsort, 45 ms with a Python loop.
- **Edge cases.** k larger than n; k = 0; zero rows and a zero query; NaN in the data (filter first); the query being a row of the table (exclude it); ties (say the rule; `kind="stable"` gives row order, and argpartition does not order the k).
- **Many queries at once.** Stack them in a table Q (m, d): `scores = unit @ Q_unit.T` gives (n, m), and `np.argpartition(-scores, k - 1, axis=0)` works column by column. Watch the memory of n × m scores; do it in batches.
- **Beyond brute force.** This exact search reads every row. For millions of rows and many queries per second, approximate indexes (HNSW, IVF) look at a small part of the rows and accept missing a true neighbour now and then ('How vector indexes work'). In PostgreSQL, pgvector's `<=>` operator is cosine distance.
- **Check it** against `sklearn.neighbors.NearestNeighbors(metric="cosine", algorithm="brute")`, as our tests do (it returns 1 − cosine, smallest first).

#### 2. Write a function that returns the angle between two vectors in degrees.

```python
import math

import numpy as np


def angle_degrees(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        raise ValueError("a zero vector has no direction")
    cos = float(np.dot(a, b) / (na * nb))
    cos = max(-1.0, min(1.0, cos))  # rounding can give 1.0000000000000002
    return math.degrees(math.acos(cos))
```

Points to say: θ = arccos(a · b ÷ (|a| |b|)), from 0° (same direction) to 180° (opposite); the clip, because (1, 1, 1) and (2, 2, 2) gave a cosine of 1.0000000000000002 and `math.acos` raises; the zero vector has no angle (returning 90° from a cosine of 0 would be a made-up answer); near 0° arccos loses precision (0.0000012° instead of 0 for (20, 20, 20) and (40, 40, 40)), so compare with a tolerance; for tiny angles a more precise formula is 2 × atan2(|â − b̂|, |â + b̂|) on the unit vectors â and b̂. Example: (3, 4) and (4, 3) give cos 0.96 and **16.26°**.

#### 3. What is a norm? Compare the L1 norm, the L2 norm and the max norm.

- A **norm** measures how big a vector is: ‖v‖ ≥ 0, and 0 only for the zero vector; ‖c × v‖ = |c| × ‖v‖ (twice the vector, twice the norm); and ‖a + b‖ ≤ ‖a‖ + ‖b‖ (the triangle rule: a detour is never shorter).
- **L1** = Σ|vᵢ| (the sum of the absolute values); **L2** = √(Σ vᵢ²), the usual length; **L∞** = max|vᵢ|. All are the Lp norm (Σ|vᵢ|ᵖ)^(1/p) with p = 1, 2, ∞. For the box (30, 10, 27): the sum of the sides 67, the diagonal 41.6, the longest side 30. Always ‖v‖∞ ≤ ‖v‖₂ ≤ ‖v‖₁.
- **How they treat one big number.** L2 squares, so one big difference dominates (sensitive to outliers); L1 counts every unit the same; L∞ looks only at the worst position. For distances: Euclidean (L2) for straight-line, Manhattan (L1) for grid-like moves or when big single differences should not dominate, Chebyshev (L∞) when the worst dimension decides (fits into a cube-shaped box, the moves of a king on a chessboard).
- **In machine learning:** the L2 norm is the length behind cosine similarity and Euclidean distance; L1 and L2 penalties on a model's weights (lasso and ridge) keep them small, and L1 pushes some of them to exactly 0 ('Regularization: L1 and L2'); gradient clipping limits the L2 norm of a gradient.

#### 4. What does the dot product mean geometrically?

- **Formula:** a · b = Σ aᵢbᵢ = |a| |b| cos θ. Example: (30, 10, 27) · (90, 30, 80) = 5,160 = 41.58 × 124.10 × 0.99998.
- **Shadow:** a · b ÷ |a| is the length of b's shadow (its scalar projection) on a's direction; with |a| = 1, the dot product is that shadow: how much of b points along a. (3, 4) · (1, 0) = 3.
- **Sign:** positive below 90°, zero at a right angle (orthogonal vectors), negative above 90°.
- **Why it is everywhere:** a linear model's score is the dot product of the features with the weights; a neuron is a dot product followed by a simple function; attention scores are dot products of queries and keys; for unit vectors it is the cosine, so search by meaning ranks by it. Cheap: n multiplications and n − 1 additions, and the processor does many at once.

#### 5. When would you choose cosine similarity over Euclidean distance, and when not?

- **Cosine** ignores length: use it when the direction carries the meaning and the length is noise or scale. Products of the same proportions at any size (our box and 90 × 30 × 80 cm, 0.35°); texts of different length about the same topic; customers with the same mix of purchases but different budgets. Text embeddings are usually compared by cosine, because the models were trained so.
- **Euclidean** uses length: use it when size itself matters. Products of the same size (all within 1.7 cm of our box); positions on a map over short distances; any features where "how much" counts.
- **After normalizing both sides they agree:** |a − b|² = 2 − 2 cos θ for unit vectors, so the ranking is the same. The choice only matters for vectors of different lengths.
- **Use what the model was trained with** (its card says cosine, dot product or L2), scale features with different units before Euclidean distance (centimetres against grams), and remember that a distance sorts ascending and a similarity descending.

### Answers: practice

The four gaps of `gym/049-vectors-lists-of-numbers-with-a-direction/task.py`:

```python
def l1_norm(v) -> float:
    """The L1 norm: |v1| + |v2| + ... + |vn|, the sum of the sizes of the numbers."""
    v = np.asarray(v, dtype=np.float64)
    return float(np.sum(np.abs(v)))


def angle_degrees(a, b) -> float:
    """The angle between two vectors in degrees: arccos of their cosine similarity."""
    if sim.length(a) == 0.0 or sim.length(b) == 0.0:
        raise ValueError("a zero vector has no direction, so it has no angle")
    cosine = sim.cosine_similarity(a, b)
    cosine = max(-1.0, min(1.0, cosine))  # rounding can push it a hair past 1 or -1
    return math.degrees(math.acos(cosine))


def top_k_loop(table, query, k: int) -> list[int]:
    """The k rows most like the query by cosine similarity, with a Python loop."""
    scored = []  # pairs (score, row number)
    for i, row in enumerate(table):
        scored.append((sim.cosine_similarity(row, query), i))
    scored.sort(key=lambda pair: -pair[0])  # largest first; ties keep the lower row first
    return [i for _, i in scored[:k]]  # the row numbers of the first k pairs


def top_k_numpy(table, query, k: int) -> np.ndarray:
    """The same k rows as top_k_loop(), in one line of NumPy, without a Python loop."""
    return np.argsort(-(sim.normalize_rows(table) @ sim.normalize(query)), kind="stable")[:k]
```

Things to notice:

- `np.abs` before `np.sum`: without it, [3, −4] would give −1 instead of 7.
- `max(-1.0, min(1.0, cosine))` is the clip; `np.clip(cosine, -1.0, 1.0)` does the same.
- In the loop, the key `-pair[0]` sorts by score only, largest first. Sorting the pairs themselves with `reverse=True` would also sort by score, but would put the **higher** row number first among ties, and the test of ties would fail.
- `kind="stable"` makes the one line agree with the loop on ties. With NumPy's default sort, ties may come in any order.
- The finished version, [`src/scratch/numbers/vectors.py`](../../src/scratch/numbers/vectors.py), adds the max and Lp norms, the Manhattan distance, the shadow, four measures in `row_scores()`, and a `top_k()` with argpartition that leaves out the query row and keeps ties in row order.

<!-- nav:start -->
**Previous:** [048 · Review: the SQL round](../phase-04-analytics-sql/048-review-the-sql-round.md) · **Next:** [050 · Matrices: tables that transform](050-matrices-tables-that-transform.md) · [Phase 05: Numbers, vectors and gradients](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 5 iterations)
<!-- nav:end -->
