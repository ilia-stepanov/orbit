# 052 · Drill: running totals

`ML` · `Drill` · [Phase 05: Numbers, vectors and gradients](README.md) · 30 minutes

**Goal:** learn the family of coding-round puzzles that are solved by adding the numbers up once and reusing the sums. Count the stretches of a list that add up to k, even when the list holds negative numbers, where the usual sliding window gives wrong answers; multiply all numbers except the current one without dividing; and see how the same running total can be computed by many workers at once, for numbers and for matrices. Each time, start from the slow double loop and make it fast, as the interviewer will ask, and time both on this server.

**You will learn:** what a prefix sum is, and how two of them give the sum of any stretch in one subtraction; how a hash map of prefix sums counts the stretches with sum k in one pass, and why it starts with the sum 0 counted once; why a sliding window works only when every number is positive; the product of all numbers except the current one from a product from the left and a product from the right, and the three reasons not to divide; inclusive and exclusive scans; the parallel scan, which computes a running total in log₂ n rounds, and why it also works for matrices, whose order must be kept; a recipe for the follow-up "can you make your O(n²) solution faster?"; and what all of this costs, measured.

**Words you need first:**

- **Python, list, loop, function:** Python is the programming language of this course. A **list** holds values in order, `[3, 4, 7]`, and each value has a **position** (also called an **index**), counted from 0; a **for loop** repeats the same steps for each value; a **function** is a named piece of code that takes values in and gives a value back.
- **Hash map (dictionary, Counter):** a table of key -> value pairs in which the key itself says where it is stored, so a lookup takes about the same short time with 10 keys or a million. Python's **dictionary** is one; a **Counter** is a dictionary made for counting, in which a missing key counts as 0 ('Drill: count things with Python').
- **Big O:** how the work grows with the size n of the input. O(n): twice the input, twice the time; O(n²): four times (every pair); O(n³): eight times (every triple) ('How fast is your code?').
- **Brute force:** trying every possibility; slow but clearly right, so it is the reference that a fast solution is tested against ('Drill: two numbers that add up').
- **Two pointers:** two positions in a list that move step by step, as in 'Drill: two numbers that add up'.
- **NumPy:** the Python library for fast math on whole arrays (lists or tables of numbers) at once; one NumPy line does a loop in fast compiled code. A **matrix** is a table of numbers; in NumPy, `A @ B` multiplies two matrices.
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers. `uv run pytest FOLDER` runs the tests of one folder (`uv` is the tool that runs Python with the project's packages).

> **From Tomás, head of rides:** Our app records, minute by minute, how the number of free drivers in a zone changes: +3 when three drivers finish a ride, −2 when two of them take one. Dispatch says that a zone which gains ten free drivers over a stretch of time has too many cars waiting, and wants to know how often that happens in a month. The analyst's script tries every start minute with every end minute: almost a minute for one zone and one month, and we have 400 zones and want the answer every hour. Can you make it fast, and check that the fast answer is the same?

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Ask the questions on paper, fill four gaps against the clock, run Tomás's month and the timings | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'Drill: two numbers that add up', whose routine and hash map this drill uses; three from 'How fast is your code?', whose tools time the solutions here; two from 'Window functions: running totals', the same idea in SQL; and two from further back. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 052` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **Counter** is a Python dictionary made for counting (a missing key counts as 0); **target** is the sum we look for; **big O** says how the work grows with the size n of the input.

**1.** *(review: 'Drill: two numbers that add up')* `count_pairs` counts the pairs of positions whose numbers add up to the target. In its loop, it first adds `seen[target - number]` to the count and only then counts the number itself: `seen[number] += 1`. What would the list `[5]` with the target 10 give if the two lines were swapped?

- A. 1 instead of 0: the 5 is counted first, then found as its own partner, so one position makes a "pair" with itself
- B. 0, the same as before: the order does not matter
- C. 2, because the pair is counted from both sides
- D. An error, because 5 is not in the Counter

**Your answer:**

**2.** *(review: 'Drill: two numbers that add up')* The tests of that drill run the fast solution and the brute force on thousands of **small** random lists and compare the answers. Why small lists?

- A. Because the fast solution does not work on long lists
- B. Small random lists hit the odd cases (an empty list, repeated values, one number) again and again, and the brute force stays fast enough to judge every one of them
- C. Because pytest cannot handle more than 25 numbers
- D. To measure the speed of the fast solution

**Your answer:**

**3.** *(review: 'Drill: two numbers that add up')* 3Sum (all the different triples that add up to zero) was solved in O(n²) instead of the O(n³) of three loops. How?

- A. With a dictionary of all the triples
- B. Sort the list once; then for each first number, the other two must add up to minus that number: a two sum on the rest, done with two pointers (two positions moving towards each other) in one walk
- C. By trying only the triples of neighbours in the list
- D. By stopping after the first triple found

**Your answer:**

**4.** *(review: 'How fast is your code?')* What is the time complexity of this code, for a list of n numbers?

```python
totals = []
for i in range(len(numbers)):
    totals.append(sum(numbers[i:]))  # the sum from position i to the end
```

- A. O(n): there is only one loop
- B. O(log n), because the slices get shorter
- C. O(1), because `sum` is a built-in function
- D. O(n²): `numbers[i:]` copies up to n numbers and `sum` adds them up, a hidden loop inside the visible one; n + (n − 1) + ... + 1 steps

**Your answer:**

**5.** *(review: 'How fast is your code?')* A quadratic solution (exponent k = 2) took 1.5 seconds on 8,000 numbers. With the formula t₂ = t₁ × (n₂ / n₁)^k, about how long should it take on 43,200 numbers?

- A. About 8 seconds
- B. About 15 seconds
- C. About 44 seconds
- D. About 236 seconds

**Your answer:**

**6.** *(review: 'How fast is your code?')* An interviewer asks for a solution in "O(1) extra space". What does **extra space** count?

- A. All the memory of the program, the input included
- B. Only the memory of the answer
- C. The memory the solution needs besides its input: a dictionary or a copy it makes counts, the list it was given does not
- D. The disk space of the code

**Your answer:**

**7.** *(review: 'Drill: count things with Python')* Two sum with a dictionary of the numbers already seen is O(n) in time, and two loops are O(n²). What does it mean that the dictionary "trades memory for time"?

- A. It keeps up to n numbers in the dictionary, O(n) extra memory, to avoid looking at every pair; the two loops need no extra memory but much more time
- B. It saves memory by deleting the numbers it has seen
- C. It uses the disk instead of the processor
- D. It is faster only when the list is sorted

**Your answer:**

**8.** *(review: 'Window functions: running totals')* What does each row of `sum(revenue) OVER (ORDER BY day ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)` show? (A **window function** computes a value over a group of rows and keeps every row.)

- A. The revenue of that day only
- B. The total revenue of all days, the same on every row
- C. The average revenue of the last seven days
- D. The running total: the revenue from the first day up to and including that day

**Your answer:**

**9.** *(review: 'Window functions: running totals')* Before window functions, a running total was written as a **self-join** (each row of the table paired with every earlier row, then grouped). On the shop's orders it took 192 ms for 1,000 orders, 763 ms for 2,000 and 2,906 ms for 4,000; the window function took 91 ms for all 98,666 orders. Why?

- A. The self-join reads the data from disk, the window function from memory
- B. The window function runs on the graphics card
- C. The self-join makes n × (n + 1) / 2 pairs, O(n²), four times the work per doubling; the window function walks the sorted rows once and adds each value to the total so far, O(n) after sorting
- D. The self-join counts every order twice

**Your answer:**

**10.** *(review: 'Joins and their traps')* Order `03ecec24...` has 2 items and 2 payments. What does `order_items JOIN order_payments ON order_id` give for it, and what happens to `sum(price)` over the result?

- A. 2 rows, and the sum is right
- B. 2 rows, and the sum doubles
- C. 4 rows, and the sum is right
- D. 4 rows (2 × 2, **fan-out**: each item meets each payment), so each item's price appears twice and the sum doubles

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

A family of puzzles, all solved by adding up once and reusing the sums, and what to say when the interviewer asks for something faster than the double loop. Every new word is explained the first time it appears.

### 1. The running total, and the sum of any stretch in one subtraction

A **running total** is the sum of everything so far: like the odometer of a car, which never shows one trip, only all the kilometres driven since the car was new. On a list, the running totals are also called **prefix sums** (a **prefix** is the start of the list, up to some position). We write them with a 0 in front, the sum of no numbers at all:

> P[0] = 0, and P[i + 1] = P[i] + x[i]

Read it as: "the prefix sum number 0 is zero, and each next prefix sum is the one before it plus the next number of the list". Here x is the list, x[i] its number at position i, and P[i] is the sum of the first i numbers (positions 0 to i − 1). A list of n numbers has n + 1 prefix sums. Worked example, the list `x = [3, 4, 7, 2, −3, 1, 4, 2]`:

| i | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| x[i] | 3 | 4 | 7 | 2 | −3 | 1 | 4 | 2 | |
| P[i] | 0 | 3 | 7 | 14 | 16 | 13 | 14 | 18 | 20 |

One pass, one addition per number: O(n). The trap is to compute each prefix sum with a new `sum()` of the start of the list: that is n + (n − 1) + ... additions, O(n²), the hidden loop of 'How fast is your code?'.

**The sum of any stretch.** A **stretch** is a run of numbers that sit next to each other, such as `[4, 7, 2]` in the list above (puzzles call it a **subarray**; a **subsequence** may skip numbers, a subarray may not). Its sum is one subtraction:

> sum of x[i] + ... + x[j − 1] = P[j] − P[i]

Read it as: "the sum of the numbers from position i up to position j, j not included, is the prefix sum at j minus the prefix sum at i": everything up to j, minus everything before i. Worked example: 4 + 7 + 2 (positions 1 to 3) = P[4] − P[1] = 16 − 3 = 13. With the odometer: the length of one trip is the reading at its end minus the reading at its start. Build P once in O(n), and every stretch sum afterwards costs O(1), however long the stretch. In the practice, the free drivers a zone gained over the whole second week (minutes 10,080 to 20,160) come out of one subtraction.

**In the tools.** Python has `itertools.accumulate(x)` (a running total without the 0 in front), NumPy has `np.cumsum(x)` ("cumulative sum"), and SQL (the language of databases) has the window function `sum(x) OVER (ORDER BY ... ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`: if you did 'Window functions: running totals', it is the same running total, and the database computes it in the same single pass, which is why it beat the self-join that pairs every row with every earlier one. The general name of the operation is a **scan**: a running sum, a running product, a running maximum. An **inclusive** scan includes the current number (3, 7, 14, ...); an **exclusive** scan stops right before it (0, 3, 7, ...), which is P without its last value.

### 2. Count the stretches that add up to k: from three loops to one pass

The interview question (*Subarray Sum Equals K* on LeetCode, the best-known site of interview puzzles; among the most asked): *"Given a list of whole numbers and a number k, count the stretches whose sum is exactly k."* The numbers may be negative. For the list above and k = 7 the answer is 4: `[3, 4]`, `[7]`, `[7, 2, −3, 1]` and `[1, 4, 2]`.

A list of n numbers has n × (n + 1) / 2 stretches (n choices of start, and for each start the ends from there on): 36 for 8 numbers, **933,141,600** for the 43,200 minutes of Tomás's month.

**Three loops, O(n³).** For each start i and each end j, add up the stretch again: `sum(x[i : j + 1]) == k`. On 400 numbers it took **88.7 ms**, and doubling from 200 to 400 numbers made it 7.0 times slower: close to the 8 of n³.

**Two loops, O(n²).** The inner loop repeats work: the sum of `x[i..j]` is the sum of `x[i..j − 1]` plus `x[j]`. Keep a running total for each start:

```python
count = 0
for i in range(len(x)):
    total = 0
    for j in range(i, len(x)):
        total += x[j]  # the sum of x[i..j], from the one before
        if total == k:
            count += 1
```

On 8,000 numbers: **1,366 ms**; on Tomás's month: **50 seconds**. That is the analyst's script.

**One pass with a hash map, O(n).** Use the stretch formula of part 1 backwards. The stretch that ends at position j − 1 and starts at position i adds up to k exactly when:

> P[j] − P[i] = k, that is, P[i] = P[j] − k

Read it as: "a stretch ending here has the sum k exactly when some earlier prefix sum equals the current prefix sum minus k". So walk through the list once, keep the current prefix sum, and keep a **hash map of sums**, a Counter from each prefix sum seen so far to how many times it appeared. At each number, the count grows by the number of earlier prefix sums equal to `current − k`:

```python
seen = Counter({0: 1})  # the empty start: before the first number the sum is 0
total = count = 0
for number in x:
    total += number  # the prefix sum up to and including this number
    count += seen[total - k]  # each earlier prefix sum equal to total - k starts one stretch
    seen[total] += 1  # store AFTER looking up
```

It is two sum again ('Drill: two numbers that add up'), on the prefix sums instead of the numbers, and with a subtraction instead of an addition: "find an earlier partner at a distance of exactly k".

Worked example, the list above with k = 7 (the prefix sums are those of the table in part 1):

| Number | Prefix sum | Looks for (sum − 7) | Found how often | Count | Stretch found |
|---|---|---|---|---|---|
| 3 | 3 | −4 | 0 | 0 | |
| 4 | 7 | 0 | 1 (the start) | 1 | `[3, 4]` |
| 7 | 14 | 7 | 1 | 2 | `[7]` |
| 2 | 16 | 9 | 0 | 2 | |
| −3 | 13 | 6 | 0 | 2 | |
| 1 | 14 | 7 | 1 | 3 | `[7, 2, −3, 1]` |
| 4 | 18 | 11 | 0 | 3 | |
| 2 | 20 | 13 | 1 | 4 | `[1, 4, 2]` |

**Why `Counter({0: 1})`.** A stretch that starts at position 0 has the sum P[j] − P[0], and P[0] = 0 is the sum *before* the first number. Without the 0 counted once, these stretches are lost: for `[3, 4]` and k = 7, `[3, 4]` itself is never found. This is the most common bug in an interview.

**Why look up before storing.** If the current sum were stored first, with k = 0 every position would find itself: `[1]` with k = 0 would give 1 (an "empty stretch") instead of 0. The same rule as in two sum: a number never pairs with itself.

**Why a Counter and not a set.** The same prefix sum can appear many times (14 appears twice above), and each earlier copy starts a different stretch. With zeros it adds up fast: `[0, 0, 0]` with k = 0 has 6 stretches, all of them.

Cost: **O(n) time** (one lookup and one update per number, each O(1) on average) and **O(n) extra memory** (up to n + 1 different prefix sums). Measured: 8,000 numbers **1.88 ms** instead of 1,366 ms; the whole month **11.5 ms** instead of 50 s, about 4,300 times faster.

### 3. Why the sliding window gives wrong answers here

A **sliding window** is two pointers that both move to the right: the right one adds a number to the window, the left one takes a number out. For "count the stretches with sum k" it goes: add the next number on the right; while the sum is bigger than k, take numbers out on the left; if the sum equals k, count one. O(n) time and **O(1) extra memory**, better than the hash map.

It relies on one fact: **adding a number makes the sum bigger, and taking one out makes it smaller.** That is true only when every number is positive. Then, for each right end, the sums of the windows ending there shrink as the left end moves right, so at most one of them can equal k, and the window finds it.

With a zero or a negative number the fact breaks:

- `[1, −1, 1]` with k = 1 has 3 stretches: `[1]`, the last `[1]`, and `[1, −1, 1]`. The window finds 2: it counts one stretch per right end, and two stretches end at the last position.
- `[0, 0]` with k = 0 has 3 stretches (`[0]`, `[0]`, `[0, 0]`); the window finds 2.
- On the first day of Tomás's zone (1,440 minutes, changes from −3 to +3), the window found **3** stretches with the gain 10; there are **18,082**.

So the clarifying question **"can the numbers be negative or zero?"** decides the algorithm: positive only, a sliding window (O(1) memory); otherwise, a hash map of prefix sums. Say it out loud in the interview: it shows that you know why the window works, not only that it exists.

### 4. The product of all numbers except the current one

The second classic (LeetCode's *Product of Array Except Self*): *"Return a list in which position i holds the product of all the numbers except the one at position i. Do it in O(n), without division."* For `[1, 2, 3, 4]` the answer is `[24, 12, 8, 6]`: 24 = 2 × 3 × 4, 12 = 1 × 3 × 4, and so on. An everyday version: a price goes through several multipliers (a discount × a tax × a fee), and you want to know the final price without each one of them.

**Brute force:** for each position, multiply all the others: O(n²). 8,000 numbers: **2,993 ms**.

**Why not divide?** Multiply everything once, then divide by each number: O(n), and it is what most people think of first. Three reasons it is not the answer:

1. **Zero.** For `[0, 1, 2]` the product of all is 0, and position 0 needs 1 × 2 = 2, which 0 divided by 0 cannot give (Python stops with `ZeroDivisionError`). It can be patched (count the zeros: with two or more, every answer is 0; with one, only the zero's position gets the product of the others), but the patch is three special cases.
2. **Numbers with a decimal point.** Computers store them only approximately. For `[0.1, 3.0]`, the product is 0.30000000000000004, and divided by 3.0 it gives 0.10000000000000002 instead of 0.1. Multiplying without dividing gives exactly 0.1 here.
3. **The interviewer forbids it**, to see whether you find the idea below. (And in some number systems there is no division at all, such as arithmetic "modulo a number", which keeps only the remainder after dividing by that number and is used in cryptography and hashing.)

**The idea: a product from the left and a product from the right.**

> answer[i] = L[i] × R[i]

Read it as: "the answer at position i is the product of everything to the left of i times the product of everything to the right of i". L and R are **exclusive** running products (part 1): L[i] multiplies positions 0 to i − 1, R[i] multiplies positions i + 1 to n − 1, and the product of no numbers is 1. Worked example, `[1, 2, 3, 4]`:

| i | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| number | 1 | 2 | 3 | 4 |
| L[i], everything left | 1 | 1 | 1 × 2 = 2 | 1 × 2 × 3 = 6 |
| R[i], everything right | 2 × 3 × 4 = 24 | 3 × 4 = 12 | 4 | 1 |
| answer = L × R | 24 | 12 | 8 | 6 |

Two passes, O(n) time. **The follow-up: O(1) extra space.** The answer list does not count as extra (it is the output). Write L into the answer list in the first pass; in the second pass, from right to left, keep R in one variable and multiply it in. Nothing else is stored. Zeros need no special case: a 0 makes every L or R that includes it 0, as it should.

Measured on a million numbers (−1 and 1, so the products stay small): two passes **104 ms**, division (with the zero patch) **76 ms**, NumPy **12 ms** (`np.cumprod`, the running product, from each side). In Python the division is a little faster: the reason not to use it is correctness, not speed.

### 5. Many workers at once: the parallel scan, for numbers and for matrices

A running total looks impossible to share between workers: each value needs the one before it. A graphics card has thousands of small cores (processing units) that want independent work. The way out uses one property of addition: it can be **grouped** in any way, (a + b) + c = a + (b + c). This is called being **associative**.

**The Hillis-Steele scan** (Hillis and Steele, 1986). Work in rounds with a step s = 1, 2, 4, 8, ...: in each round, **every position i ≥ s adds the value that sits s places to its left**, all positions at the same time. Worked example, 1 to 8:

| | pos 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| start | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| after step 1 | 1 | 3 | 5 | 7 | 9 | 11 | 13 | 15 |
| after step 2 | 1 | 3 | 6 | 10 | 14 | 18 | 22 | 26 |
| after step 4 | 1 | 3 | 6 | 10 | 15 | 21 | 28 | 36 |

After the round with step s, each position holds the sum of the last 2 × s values up to it (or of all of them, near the start): after step 1 the last two, after step 2 the last four, after step 4 the last eight. So n numbers need **log₂ n rounds, rounded up** (log₂ n is how many times you can halve n until 1 is left: 3 for 8 numbers, 20 for a million). In NumPy one round is one line, `x[step:] = x[step:] + x[:-step]`: the right side is computed in full before it is written, so no value is used after it has changed in the same round.

The price is extra work: each round does almost n additions, so about n × log₂ n in all (17 additions for 8 numbers, instead of 7 one by one). On this server's processor, which runs the rounds one after another, the 20-round scan of a million numbers took **36 ms**, against **1.7 ms** for `np.cumsum`. The gain appears only with many workers. **Blelloch's scan** (Blelloch, 1990) fixes the waste: one pass up a tree of partial sums and one pass down, about 2 × log₂ n rounds and only about 2n operations, the same order as one by one. Graphics card libraries offer scans as a ready building block (in PyTorch, `torch.cumsum` runs on the card).

**Matrix prefix products.** The rounds need only associativity, so they work for any associative operation: a running product, maximum, minimum, and the **product of matrices**. Matrix multiplication can be grouped freely, (A @ B) @ C = A @ (B @ C), but its order cannot change: A @ B is usually not B @ A (it is not **commutative**). So in each round the part from the left must come first: `p[step:] = p[:-step] @ p[step:]`. NumPy's `@` on a stack of matrices multiplies them pair by pair in one call.

Two examples you can check by hand:

- **Fibonacci.** The matrix F = [[1, 1], [1, 0]] multiplied by itself n times holds the Fibonacci numbers (1, 1, 2, 3, 5, 8, ..., each the sum of the two before it): the running products of ten copies of F have 1, 1, 2, 3, 5, 8, 13, 21, 34, 55 in their top-right corner. A test of the practice checks it.
- **A running balance with interest.** A savings account gets 10% interest and then a deposit of 100 each year: balance_t = 1.1 × balance_(t−1) + 100. Each year is a 2 × 2 matrix M_t = [[1.1, 0], [100, 1]], and the row [balance, 1] times M_t gives [1.1 × balance + 100, 1]. From 0, the running products give 100, 210 and 331 after three years. Any rule of the form "new = a × old + b" turns into running products of matrices this way, and so can be computed in rounds.

That last trick is why the question appears in machine learning interviews: a recurrence "new state = a × old state + b" over a long sequence looks one-step-at-a-time, but as a scan it runs in log₂ n rounds on a graphics card. The Mamba models (Gu and Dao, 2023) train exactly such a recurrence with a parallel scan, citing Blelloch's algorithm.

We timed running products of rotation matrices (2 × 2 matrices that turn a point around the centre; turning by a and then by b is turning by a + b, so the exact answer is known). On 100,000 matrices: one by one in a Python loop **181 ms**, in 17 rounds of NumPy **309 ms**; the largest difference from the exact answer was 1.2 × 10⁻¹³ (rounding of numbers with a decimal point, which grows a little with the number of steps). Again: on one processor the rounds lose, because they do more work; their gain is parallel hardware.

### 6. "Can you make it faster?": from the double loop to linear time

After almost every brute-force answer, the interviewer asks: *"This is O(n²). Can you do better?"* A recipe:

1. **Say what the inner loop does.** In the counting puzzle: "for each start, it adds up the stretches again, and it looks for an end with the right sum."
2. **Find the repeated work, and the search.** Repeated sums: store them (prefix sums). A search for a partner value: a hash map. A search in sorted data: two pointers or binary search (halving the sorted list at each step). A window whose sum only grows or only shrinks: a sliding window.
3. **Say the new cost, time and memory, before coding.** "One pass with a hash map: O(n) time, O(n) extra memory."
4. **Check the limits.** If the answer itself has n² items (for example "list every stretch with sum k"), no algorithm can be faster than writing them out; *counting* them can be.

| What the inner loop does again and again | Store it in | Example |
|---|---|---|
| adds up a stretch | prefix sums | the sum of any stretch, counting stretches with sum k |
| looks for a value that completes the current one | a hash map | two sum, stretches with sum k |
| looks for a value in sorted data | two pointers, binary search | two sum on a sorted list, 3Sum |
| slides a window over numbers that are all positive | a sliding window | stretches of positive numbers with sum k |
| multiplies everything except one item | a product from each side | product of all numbers except the current one |
| recomputes the best value so far | a running maximum or minimum | the best day to buy and to sell a stock |

The same move in SQL is replacing a self-join by a window function; in NumPy, replacing a Python loop by one array operation.

### 7. The variants interviewers swap in

- **The longest stretch with sum k.** Store in the hash map the *first* position at which each prefix sum appeared, not a count; at each position, the stretch from right after that first position is the longest ending here.
- **Stretches whose sum can be divided by m.** Two prefix sums with the same remainder after division by m enclose a stretch whose sum divides by m: count the remainders. In Python, `-7 % 5` is 3, never negative; in Java and C++ the remainder can be negative and needs fixing.
- **As many 0s as 1s.** Write every 0 as −1: a stretch with as many of each has the sum 0.
- **Sums of rectangles in a table** (an image, a grid of a map). The **summed-area table** P[r][c] holds the sum of everything above and left of row r and column c, and the sum of any rectangle comes from its four corners: P[r₂][c₂] − P[r₁][c₂] − P[r₂][c₁] + P[r₁][c₁]. Read it: "the big block, minus the strip above, minus the strip on the left, plus the corner that was taken away twice". Worked example on the table 1 2 3 / 4 5 6 / 7 8 9: the lower-right block 5 + 6 + 8 + 9 = 28 = 45 − 6 − 12 + 1.
- **The list changes between questions.** Prefix sums must then be rebuilt after each change, O(n); a **Fenwick tree** (a small tree of partial sums stored in a list) answers each question and each change in O(log n).

### 8. What the measurements say

All times are medians (the middle value after sorting several runs) from [`time_running_totals.py`](../../labs/052-drill-running-totals/time_running_totals.py), with numbers from −3 to 3 and k = 10:

| n numbers | three loops | two loops | hash map |
|---|---|---|---|
| 100 | 4.0 ms | 0.17 ms | 0.04 ms |
| 200 | 12.7 ms | 0.70 ms | 0.06 ms |
| 400 | 88.7 ms | 3.20 ms | 0.12 ms |
| 1,000 | | 21.7 ms | 0.28 ms |
| 2,000 | | 94.1 ms | 0.56 ms |
| 4,000 | | 343.0 ms | 1.03 ms |
| 8,000 | | 1,366.0 ms | 1.88 ms |
| 43,200 (the month) | | 50 s (one run) | 11.5 ms |
| 100,000 | | | 27.1 ms |
| 1,000,000 | | | 279.0 ms |

- **Two loops** grew about four times per doubling (343 to 1,366 ms: 4.0 times): O(n²). The best line through 1,000 to 8,000 numbers (the fit of 'How fast is your code?') has the exponent 1.98 and predicted **39 s** for the month; the one real run took **50 s**, about a quarter more. The longer list falls out of the processor's **caches** (small, very fast memory next to the processor) more often, the effect that 'How fast is your code?' measured too: extrapolating five times beyond the largest size is a guess for the shape, not for the seconds.
- **The hash map** grew about twice per doubling, and ten times from 100,000 to a million: O(n). It answers Tomás: 400 zones × 11.5 ms is about 5 seconds per hour, instead of 400 × 50 s, more than five hours.
- **Three loops** grew 7.0 times from 200 to 400: O(n³). It is the version without the running total; nobody should write it, but it shows the first speed-up.

### Key terms

| Term | Meaning |
|---|---|
| **Running total** | The sum of everything so far, like a car's odometer; on a list, the same as the prefix sums |
| **Prefix sum** | P[i], the sum of the first i numbers of a list, with P[0] = 0; built in one pass, O(n) |
| **Stretch (subarray)** | Numbers that sit next to each other in a list; a subsequence may skip numbers, a subarray may not |
| **Range sum** | The sum of a stretch from two prefix sums: P[j] − P[i], in O(1) |
| **Hash map of sums** | A Counter from each prefix sum seen so far to how often it appeared; it finds the stretches with sum k in one pass |
| **Sliding window** | Two pointers that both move right, adding numbers on the right and removing them on the left; right for sums only when every number is positive |
| **Scan** | The general running operation: a running sum, product, maximum; inclusive counts the current item, exclusive stops right before it |
| **Exclusive running product** | The product of everything before a position (or after it); the product of no numbers is 1 |
| **Associative** | An operation that can be grouped in any way: (a + b) + c = a + (b + c); needed for a parallel scan |
| **Commutative** | An operation whose order can change: a + b = b + a; matrix multiplication is associative but not commutative |
| **Parallel scan** | A running total computed in rounds by many workers at once: Hillis-Steele in log₂ n rounds with about n log₂ n operations, Blelloch in about 2 log₂ n rounds with about 2n |
| **Matrix prefix products** | The running products M₀, M₀ @ M₁, M₀ @ M₁ @ M₂, ...; computed in rounds like a scan, keeping the order |
| **From quadratic to linear time** | Replacing the inner loop of an O(n²) solution by stored work: prefix sums, a hash map, two pointers, a window |
| **Summed-area table** | Prefix sums of a table: the sum of any rectangle from four corners |

### Common mistakes

- Starting the hash map empty instead of with `Counter({0: 1})`: every stretch that starts at position 0 is lost.
- Storing the current prefix sum before looking up `total − k`: with k = 0 each position counts itself.
- Using a set instead of a Counter: a prefix sum that appeared twice starts two stretches, not one.
- Using a sliding window on numbers that can be zero or negative: it silently finds fewer stretches (3 instead of 18,082 on Tomás's first day).
- Computing each prefix sum with a new `sum()` of the start of the list: O(n²) again.
- An off-by-one in the range sum: P[j] − P[i] covers positions i to j − 1, not to j.
- Dividing in "product except self": a zero breaks it, numbers with a decimal point drift, and the interviewer said no.
- Multiplying matrices in a scan in the wrong order: `p[step:] @ p[:-step]` gives a different, wrong product, because A @ B is usually not B @ A.
- Writing a round of the scan in a plain Python loop that updates the list in place from left to right: a value changed earlier in the round is added again. NumPy's `x[step:] + x[:-step]` builds the new values first.
- Saying "O(n)" without the memory: the hash map is O(n) extra memory; the window and "product except self" are O(1) besides the output.

### Read more

- Wikipedia, [*Prefix sum*](https://en.wikipedia.org/wiki/Prefix_sum): running totals, the parallel scans of Hillis-Steele and Blelloch, with pictures of the rounds.
- Guy Blelloch, [*Prefix sums and their applications*](https://www.cs.cmu.edu/~guyb/papers/Ble93.pdf) (1990, later a book chapter): the work-efficient scan and a long list of problems it solves.
- NVIDIA, GPU Gems 3, [*Parallel prefix sum (scan) with CUDA*](https://developer.nvidia.com/gpugems/gpugems3/part-vi-gpu-computing/chapter-39-parallel-prefix-sum-scan-cuda): both scans on a graphics card, step by step.
- NumPy documentation, [*numpy.cumsum*](https://numpy.org/doc/stable/reference/generated/numpy.cumsum.html): the running total of an array, along any axis.
- Tech Interview Handbook, [*Array cheatsheet*](https://www.techinterviewhandbook.org/algorithms/array/): prefix sums, sliding windows and the other array techniques interviewers expect.
- Wikipedia, [*Summed-area table*](https://en.wikipedia.org/wiki/Summed-area_table): prefix sums of a table, the four-corner rule.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No database and no graphics card are needed.

This is a drill: you write the key lines yourself, against the clock. The task is the file [`gym/052-drill-running-totals/task.py`](../../gym/052-drill-running-totals/task.py), with four gaps marked `# YOUR CODE`, and its tests are in [`test_task.py`](../../gym/052-drill-running-totals/test_task.py) next to it. The ready parts of the file: the stretch sum from two prefix sums, the brute force and the sliding window for counting, the brute-force product, the running products of matrices in rounds, and Tomás's made-up zone. The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. The routine on paper (2 min)

Take Tomás's task as an interview question: *"Given the change of free drivers for each minute, count the stretches of minutes in which the zone gained exactly 10."* Out loud, or on paper, in two minutes, the first steps of the routine of 'Drill: two numbers that add up':

1. **Restate** it in one sentence: "count the subarrays whose sum is k".
2. Ask the **clarifying questions** (questions about the task whose answers change the code). The one that decides everything: *can the numbers be negative or zero?* (Yes: a driver who takes a ride is −1, a quiet minute is 0.) Then: does a stretch need at least one minute? Count the stretches, or list them? How long can the list be?
3. Say the **brute force** and its cost: two loops with a running total, O(n²). Then the plan: a hash map of prefix sums, O(n) time and O(n) memory; and why not a sliding window.

### 2. Fill four gaps, against the clock (5 min)

Set a timer for five minutes. The gaps, each with its hint in the file:

1. `prefix_sums`: the running totals with 0 in front (2 lines).
2. `count_subarrays_k`: the hash map of prefix sums (6 lines). Remember the 0 counted once, and look up before you store.
3. `product_except_self`: the product from the left, then from the right (8 lines). A test reads your function with **ast** (Python's own module that reads code as a tree of its parts) and fails if it finds a division.
4. `scan_sums`: one round of the parallel scan in one NumPy line, then double the step and count the round (3 lines). Delete the `break` line that stands in for your code.

```bash
uv run pytest gym/052-drill-running-totals
```

Before you write anything: `9 failed, 6 passed` (the six that pass test the ready parts, and the speed of functions that do nothing yet). When all your lines are right: `15 passed`. The tests compare your functions with brute force on thousands of small random lists with negative numbers and zeros, compare `scan_sums` with `np.cumsum` at lengths from 0 to 1,025, and check speed: `count_subarrays_k` gets 200,000 numbers and fails after 1 second (two loops would check 20 billion stretches).

### 3. Tomás's month (1 min)

Run the whole file on Tomás's made-up zone: 43,200 minutes (30 days), each a change from −3 to +3 made by a random number generator with a fixed **seed** (start value), so everyone gets the same month. Ride data is not in the shop's database, so the page makes it up.

```bash
uv run python gym/052-drill-running-totals/task.py
```

```
43,200 minutes; how often each change happened:
  -3: 6,189, -2: 6,241, -1: 6,145, +0: 6,166, +1: 6,129, +2: 6,243, +3: 6,087
first day, brute force:     18,082 stretches
first day, hash map:        18,082 stretches
first day, sliding window:  3 (wrong: negatives)
whole month, hash map:      2,226,602 stretches
free drivers gained in the second week: -105
product except self of [1, 2, 3, 4]: [24, 12, 8, 6]
scan of 1..8: [1, 3, 6, 10, 15, 21, 28, 36] in 3 rounds
```

Read it as Tomás would. On the first day, the brute force and the hash map agree: **18,082** stretches gained exactly 10 drivers; the sliding window found **3**, because drivers leave as well as arrive. Over the month the hash map found **2,226,602** stretches, out of 933,141,600 possible ones. The second week, from minute 10,080 to minute 20,160, ended with 105 free drivers fewer than it started: one subtraction of two prefix sums.

The count is right, and too big to be useful: the stretches overlap, so one burst of arrivals is counted thousands of times (minutes 100 to 160, 101 to 160, 100 to 161, ...). The question to take back to Dispatch is what they want to act on: perhaps the minutes at which the zone has 10 more free drivers than an hour before, which is one subtraction of two prefix sums per minute. Fast code for the wrong question helps nobody; the clarifying question "what will you do with the number?" belongs in the routine too.

### 4. The timings (2 min)

[`time_running_totals.py`](../../labs/052-drill-running-totals/time_running_totals.py) has its own finished versions of every solution, so it works before you fill the gaps, and times them at growing sizes with `time_call()` from 'How fast is your code?' (a warm-up, then several timings; every time is a **median**, the middle value after sorting, because other programs share this server). It takes about a minute; `--with-month` also runs the two loops on the whole month once, which adds about a minute:

```bash
uv run python labs/052-drill-running-totals/time_running_totals.py --with-month
```

Ours:

```
1. Count the stretches with sum k = 10, numbers from -3 to 3 (median ms)
          n  three loops    two loops     hash map
        100         4.03         0.17         0.04   (10 stretches)
        200        12.70         0.70         0.06   (248 stretches)
        400        88.69         3.20         0.12   (1,150 stretches)
      1,000                     21.74         0.28   (12,407 stretches)
      2,000                     94.12         0.56   (24,363 stretches)
      4,000                    342.98         1.03   (56,261 stretches)
      8,000                   1365.97         1.88   (177,211 stretches)
    100,000                                  27.13   (5,367,868 stretches)
  1,000,000                                 278.95   (161,792,292 stretches)

2. Tomás's month, 43,200 minutes, k = 10
   hash map:   11.5 ms (median of 7)
   two loops:  predicted 39 s from the sizes 1,000, 2,000, 4,000, 8,000
               (best line: exponent k = 1.98)
   two loops:  measured 50 s (one run)
   both found 2,226,602 stretches: True

3. Product of all numbers except the current one, numbers -1 and 1 (median ms)
          n    two loops   two passes     division
      1,000        45.21         0.09         0.08
      2,000       183.83         0.17         0.15
      4,000       757.36         0.49         0.38
      8,000      2992.56         0.71         0.60
    100,000                     10.64         7.68
  1,000,000                    104.02        75.83
  NumPy, 1,000,000 numbers: 12.01 ms

4. Prefix sums of 1,000,000 numbers (median of 7, ms)
   Python loop                     54.33
   itertools.accumulate            36.27
   np.cumsum                        1.68
   scan in 20 rounds (NumPy)       36.38

5. Running products of 2 x 2 rotation matrices (median of 5, ms)
          n  rounds  Python loop  scan in rounds  largest error
      1,000      10         1.87            1.85        6.2e-15
     10,000      14        17.75           24.43        1.9e-14
    100,000      17       180.51          308.81        1.2e-13
```

We ran it four times (the first time with an earlier draft of the script, which differed only in parts 2 and 5). In the three runs made while the server was quiet, most times stayed within about 15% of these (two loops on 8,000 numbers 1,307 to 1,366 ms, the hash map on a million numbers 279 to 322 ms), and the month's two loops took 45 s and 50 s; in a run made while other programs kept 30 processor cores busy, the small sizes came out up to three times slower and the month took 55 s. The counts never changed. Yours will differ a little. What to look at:

- **Part 1:** three loops eight times slower per doubling, two loops four times, the hash map twice: O(n³), O(n²), O(n).
- **Part 2:** the month in 11.5 ms instead of 50 s; and the prediction from small sizes was about a quarter too low.
- **Part 3:** two passes and division are both O(n), the double loop 4,200 times slower already at 8,000 numbers; NumPy does the same two passes 9 times faster than Python.
- **Parts 4 and 5:** on one processor, the rounds of the parallel scan cost more than one pass: 36 ms against 1.7 ms for `np.cumsum`, and 309 ms against 181 ms for 100,000 matrices. Their gain needs many workers at once.

### What you built

- Prefix sums and the stretch sum in O(1): `prefix_sums` and `range_sum` in [`gym/052-drill-running-totals/task.py`](../../gym/052-drill-running-totals/task.py)
- Counting the stretches with sum k in one pass with a hash map of prefix sums, checked against brute force on 2,000 random lists with negative numbers, and the proof that the sliding window fails on them
- The product of all numbers except the current one, without division, and one round of the parallel scan in NumPy, checked by [`test_task.py`](../../gym/052-drill-running-totals/test_task.py)
- The timing of every solution at growing sizes: [`labs/052-drill-running-totals/time_running_totals.py`](../../labs/052-drill-running-totals/time_running_totals.py)
- An answer for Tomás: 11.5 ms per zone and month instead of 50 s, the same count, and a better question to ask Dispatch.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **prefix sum** P[i] is the sum of the first i numbers of a list, with P[0] = 0; a **stretch** is numbers that sit next to each other; a **hash map** (here a Counter, a dictionary made for counting) finds a key in about the same short time however many keys it holds; a **scan** is a running total, product or maximum.

**1.** For the list `[3, 4, 7, 2]` the prefix sums are `[0, 3, 7, 14, 16]`. What does `range_sum(sums, 1, 3)` give?

- A. 14, the prefix sum at position 3
- B. 7, the number at position 2
- C. 3, the prefix sum at position 1
- D. 11 = P[3] − P[1] = 14 − 3: the numbers at positions 1 and 2, 4 + 7

**Your answer:**

**2.** `count_subarrays_k` starts with `seen = Counter({0: 1})`. What goes wrong with an empty `Counter()`?

- A. The stretches that start at position 0 are lost: their sum is P[j] − P[0], and P[0] = 0 must be there to be found; `[5]` with k = 5 would give 0 instead of 1
- B. Nothing: the 0 is added at the first number anyway
- C. The function becomes O(n²)
- D. Negative numbers stop working, but positive ones still work

**Your answer:**

**3.** On the first day of Tomás's zone, the hash map found 18,082 stretches that gained 10 drivers, the sliding window 3. Why is the window wrong?

- A. It is right; the hash map counts some stretches twice
- B. The window drops numbers on the left whenever the sum is too big, which assumes that dropping a number makes the sum smaller; with negative numbers and zeros that is false, and it misses stretches
- C. The window needs the list to be sorted
- D. The window works only for k = 0

**Your answer:**

**4.** How many stretches of `[0, 0, 0]` add up to 0?

- A. 3
- B. 6
- C. 7
- D. 9

**Your answer:**

**5.** On Tomás's month (43,200 minutes), two loops took 50 s and the hash map 11.5 ms. Where does the difference come from?

- A. Two loops try all 933,141,600 stretches, n × (n + 1) / 2; the hash map does one lookup and one update per minute, 43,200 steps
- B. The hash map runs in NumPy, the two loops in Python
- C. The hash map uses several processor cores
- D. The two loops count more stretches

**Your answer:**

**6.** Why is "multiply everything, then divide by each number" not an accepted answer for the product of all numbers except the current one?

- A. Division is O(n²)
- B. It gives the right answers but uses more memory
- C. A zero breaks it (for `[0, 1, 2]`, position 0 needs 2, and 0 cannot be divided by 0), numbers with a decimal point drift (0.1 × 3.0 ÷ 3.0 gives 0.10000000000000002), and the interviewer forbids it
- D. Python cannot divide whole numbers

**Your answer:**

**7.** In `product_except_self([1, 2, 3, 4])`, how is the answer at position 2 made?

- A. 24, the product of all four numbers
- B. 6 = 1 × 2 × 3, the product up to and including position 2
- C. 12 = 3 × 4
- D. 8 = L × R: the product to the left, 1 × 2 = 2, times the product to the right, 4

**Your answer:**

**8.** `scan_sums` on the 8 numbers 1 to 8 took 3 rounds. What does a round with the step s do, and why 3?

- A. Every position i ≥ s adds the value s places to its left, all at once; after the step s each position holds the sum of the last 2 × s values, so 8 values need the steps 1, 2 and 4: log₂ 8 = 3
- B. Each round adds one more number, so 3 rounds handle 3 numbers
- C. Each round sorts the numbers
- D. 3 is the number of processor cores used

**Your answer:**

**9.** On this server, the 20-round NumPy scan of a million numbers took 36 ms and `np.cumsum` 1.7 ms. What follows?

- A. The parallel scan gives wrong sums
- B. On one processor, which runs the rounds one after another, the scan's extra work (about n × log₂ n additions instead of n) costs time; its gain comes only when many workers run each round at once, as on a graphics card
- C. NumPy is slow for big arrays
- D. The scan should always be preferred, because it has fewer rounds

**Your answer:**

**10.** `matrix_prefix_products` computes `p[step:] = p[:-step] @ p[step:]`. Why may the rounds group the products freely, but not swap them?

- A. Because the matrices are square
- B. Because NumPy multiplies matrices in parallel
- C. Matrix multiplication is associative, (A @ B) @ C = A @ (B @ C), which the rounds need; but it is not commutative, A @ B is usually not B @ A, so the part from the left must stay on the left
- D. It may swap them; the order of matrix products never matters

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a coding round, also write the code: the model answers have it.

A few words appear in almost every question:

- **Prefix sum:** the sum of the first i numbers of a list; two of them give the sum of any stretch.
- **Hash map:** a table of key -> value pairs with lookups in O(1) on average (Python's dictionary or Counter).
- **Sliding window:** two pointers that both move right, adding numbers on one side and removing them on the other.
- **Big O:** how the time or the memory grows with the size n of the input.

### Coding round (machine learning, AI and data engineering)

**1. Count the subarrays whose sum equals k.**

*The numbers may be negative. Say the brute force, then the hash map of prefix sums. Why does the map start with the sum 0? Walk through a small example.*

**2. Why not a sliding window? When is it the better choice?**

*What fact does the window rely on, and which numbers break it? Give a three-number example.*

**3. Return the product of all numbers except the current one, in O(n), without division. Then with O(1) extra space.**

*A product from the left and one from the right. Why not divide? Where does the answer list fit in "extra space"?*

**4. Your solution is O(n²). Can you make it faster?**

*Say what the inner loop repeats, then which structure stores it. Give the new time and memory. When is O(n²) the limit?*

**5. Compute all the prefix products of a list of matrices, in parallel.**

*What property lets you regroup the work? Which one forbids swapping? How many rounds, how much work, and where is this used?*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| ML 8 | Count the subarrays whose sum equals k (prefix sums) | [Interview questions 1 and 2](#answers-interview-questions), [Theory, parts 1 to 3](#2-count-the-stretches-that-add-up-to-k-from-three-loops-to-one-pass), [Practice, steps 2 and 3](#2-fill-four-gaps-against-the-clock-5-min) |
| ML 35 | The product of all numbers except the current one | [Interview question 3](#answers-interview-questions), [Theory, part 4](#4-the-product-of-all-numbers-except-the-current-one), [Practice, step 2](#2-fill-four-gaps-against-the-clock-5-min) |
| ML 70 | Follow-up: make a naive O(n²) solution faster | [Interview question 4](#answers-interview-questions), [Theory, parts 2, 6 and 8](#6-can-you-make-it-faster-from-the-double-loop-to-linear-time), [Practice, step 4](#4-the-timings-2-min) |
| AI 435 | Matrix prefix products and the parallel scan | [Interview question 5](#answers-interview-questions), [Theory, part 5](#5-many-workers-at-once-the-parallel-scan-for-numbers-and-for-matrices), [Practice, steps 2 and 4](#2-fill-four-gaps-against-the-clock-5-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 052 | [Drill: running totals](phase-05-numbers-and-gradients/052-drill-running-totals.md) | Drill | 7/10 | 9/10 | 2027-02-10 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 052 · Drill: running totals | Count the stretches with sum k on 43,200 numbers (Tomás's month): hash map of prefix sums | 11.5 ms | two loops: 50 s (one run), predicted 39 s | `uv run python labs/052-drill-running-totals/time_running_totals.py --with-month` |
| N+1 | 052 · Drill: running totals | Product of all numbers except the current one, 1,000,000 numbers: two passes | 104 ms (NumPy 12 ms) | two loops: 2,993 ms already at 8,000 numbers | `uv run python labs/052-drill-running-totals/time_running_totals.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 052: drill, running totals"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Drill: two numbers that add up', theory part 6 and the notes of its practice answers: the count adds the earlier copies of the partner *before* counting the current number. Swapped, the 5 is counted first (`seen[5] = 1`), then `seen[10 − 5]` finds that same 5, and one position makes a "pair" with itself: 1 instead of 0. This drill's hash map of prefix sums has the same rule: look up before storing.
*Why not the others:* B: the order decides whether a number can meet itself. C: nothing counts a pair from both sides here. D: a Counter treats a missing key as 0; it never raises an error.

**2. B.** Taught in 'Drill: two numbers that add up', theory part 3 (the reference comparison): small random inputs hit the odd cases again and again, and brute force is fast enough on them to judge thousands of lists. The tests of this drill do the same: 2,000 random lists of up to 25 numbers from −3 to 3, where zeros, negative numbers and repeated prefix sums appear all the time.
*Why not the others:* A: the fast solution works on any length; the speed is tested separately. C: pytest has no such limit. D: speed is checked by a separate test on a long list.

**3. B.** Taught in 'Drill: two numbers that add up', theory part 5: fix the first number, and the other two must add up to minus it: a two sum on the rest, which on a sorted list two pointers solve in one walk. n first numbers × one walk of up to n steps = O(n²). Reducing a new puzzle to a known one is also this page's move: counting stretches with sum k is two sum on the prefix sums.
*Why not the others:* A: storing all the triples would take O(n³) work and memory. C: the triples may use numbers anywhere in the list. D: the task asks for all the different triples.

**4. D.** Taught in 'How fast is your code?', theory part 7: look inside each line for a hidden loop. `numbers[i:]` copies the rest of the list and `sum` walks it: n steps for i = 0, n − 1 for i = 1, ..., about n × n / 2 in all. Prefix sums (this page) give the same totals in one pass: the suffix sum from i is P[n] − P[i].
*Why not the others:* A: one visible loop can hide another. B: the slices get shorter by one each time, not by half. C: built-in functions take time too; `sum` of n numbers is O(n).

**5. C.** Taught in 'How fast is your code?', theory part 4: t₂ = t₁ × (n₂ / n₁)^k = 1.5 s × (43,200 / 8,000)² = 1.5 × 5.4² = 1.5 × 29.16 ≈ 44 s. This page measured exactly that situation: the line through the small sizes predicted 39 s for Tomás's month, and the run took 50 s.
*Why not the others:* A: that is 5.4 times, linear growth. B: that is about 10 times, as if k were 1.4. D: that is 5.4³ × 1.5, cubic growth.

**6. C.** Taught in 'How fast is your code?', theory part 5: **extra space** (also called auxiliary space) is what the solution needs besides its input; interviewers almost always mean it. On this page, the hash map of prefix sums is O(n) extra space; the sliding window and "product except self" are O(1) extra space, the answer list not counted.
*Why not the others:* A: that is total space. B: the answer is usually not counted, but extra space is about what the solution builds along the way. D: code size is not space complexity.

**7. A.** Taught in 'Drill: count things with Python', theory part 6: the dictionary may hold every number, O(n) extra memory, and in exchange each partner is found with one lookup instead of a loop over all the others. Two loops need no extra memory and O(n²) time. The hash map of prefix sums makes the same trade.
*Why not the others:* B: it keeps the numbers; it deletes nothing. C: everything stays in memory. D: the dictionary works on any order; it is two pointers that need a sorted list.

**8. D.** Taught in 'Window functions: running totals', theory parts 1 and 2: the frame `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` takes, for each row, the rows from the first one up to this one, so each day shows the money made so far. It is the prefix sum of this page, in SQL.
*Why not the others:* A: that is `revenue` itself. B: that is `sum(revenue) OVER ()`, with no ORDER BY. C: that would be the frame `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` with `avg`.

**9. C.** Taught in 'Window functions: running totals', theory part 7: the self-join pairs each row with every earlier row, n × (n + 1) / 2 pairs, so each doubling made it about four times slower; the window function's `WindowAgg` step walks the sorted rows once and adds each value to the total so far. It is the same move as on this page, from two loops to one pass.
*Why not the others:* A: both read the same tables from memory. B: PostgreSQL does not use the graphics card. D: the self-join's sums are right; it does too much work, not wrong work.

**10. D.** Taught in 'Joins and their traps', theory parts 4 and 5: a join gives each key L(k) × R(k) rows, here 2 × 2 = 4, so each item row appears once per payment, and `sum(price)` counts each price twice. A total must be added up at its own grain (one row per item), before the join.
*Why not the others:* A and B: 2 rows would be one per item, as if there were one payment. C: 4 rows with a right sum is impossible: each price is in two of the rows.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 1: the sum of positions i to j − 1 is P[j] − P[i]. Here i = 1 and j = 3: P[3] − P[1] = 14 − 3 = 11, which is 4 + 7, the numbers at positions 1 and 2. Position 3 (the 2) is not included.
*Why not the others:* A: P[3] is the sum of the first three numbers, 3 + 4 + 7. B: a single number is not the stretch asked for. C: P[1] is only the first number.

**2. A.** Theory part 2: a stretch from position 0 to position j − 1 has the sum P[j] − P[0], and P[0] = 0 is the sum before the first number. The Counter must hold that 0 once for these stretches to be found. With an empty Counter, `[5]` and k = 5: the prefix sum is 5, the lookup asks for 5 − 5 = 0, finds nothing, and the answer is 0 instead of 1.
*Why not the others:* B: the prefix sums after the first number are the sums of the first one, two, three numbers; none of them is the empty start. C: the time stays O(n); only the answers are wrong. D: it breaks for every list in which a stretch starting at position 0 adds up to k.

**3. B.** Theory part 3: the window takes numbers out on the left while the sum is bigger than k, assuming that taking a number out makes the sum smaller and that one window per right end is enough. A −2 taken out makes the sum bigger; a 0 makes two windows with the same sum end at the same place. On Tomás's day it found 3 of 18,082.
*Why not the others:* A: the hash map agrees with brute force on that day and on 2,000 random lists. C: the window needs positive numbers, not a sorted list. D: it fails for k = 0 too (`[0, 0]`).

**4. B.** The stretches are `[0]` three times (at positions 0, 1 and 2), `[0, 0]` twice (0..1 and 1..2), and `[0, 0, 0]` once: 6, which is all 3 × 4 / 2 stretches. The hash map sees the prefix sum 0 four times (the start and after each number) and adds 1, 2 and 3: 6.
*Why not the others:* A: counts only the single zeros. C and D: there are only 6 stretches in a list of 3 numbers; no count can be higher.

**5. A.** Theory parts 2 and 8: 43,200 minutes have 43,200 × 43,201 / 2 = 933,141,600 stretches, and two loops visit each one; the hash map does 43,200 steps, each one lookup and one update in O(1) on average. Both found 2,226,602.
*Why not the others:* B: both are plain Python; the hash map is a Counter. C: both use one core. D: they counted the same stretches.

**6. C.** Theory part 4: with a zero the product of all is 0 and the zero's own position cannot be computed by division; numbers with a decimal point are stored approximately, so dividing a rounded product gives a rounded answer; and the task says "without division". Two passes (left and right) have none of these problems. Division can be patched for zeros, but that is three special cases.
*Why not the others:* A: division is O(n) in all; it was even a little faster in our timing (76 ms against 104 ms on a million numbers). B: it gives wrong answers or crashes with zeros. D: Python divides whole numbers with `//`.

**7. D.** Theory part 4: answer[i] = L[i] × R[i]. Left of position 2 are 1 and 2 (product 2); right of it is 4. 2 × 4 = 8, which is 1 × 2 × 4, everything except the 3.
*Why not the others:* A: that includes the 3. B: that includes the 3 and leaves out the 4. C: that includes the 3 and leaves out 1 and 2.

**8. A.** Theory part 5: the step doubles each round, and after the step s each position holds the sum of the last 2 × s values (or all of them, near the start). For 8 values, the steps 1, 2 and 4 make each position the sum of the last 8, that is of everything: log₂ 8 = 3 rounds. For a million numbers, 20 rounds.
*Why not the others:* B: one number per round would need 8 rounds for 8 numbers; the rounds double. C: nothing is sorted. D: the number of rounds depends on n, not on the hardware.

**9. B.** Theory part 5 and practice step 4: each round touches almost all n values, so 20 rounds do about 20 million additions where `np.cumsum` does one million, and this processor runs the rounds one after another. The scan's sums are right (the script checks them against `np.cumsum`); its advantage is that all positions of a round can be done at the same time, which needs many workers, such as the thousands of cores of a graphics card.
*Why not the others:* A: the script checks the sums and they agree. C: `np.cumsum` did a million numbers in 1.7 ms. D: fewer rounds are not less work; on one processor, work is what costs time.

**10. C.** Theory part 5: the rounds regroup the product, combining pieces that were computed separately, which is allowed because matrix multiplication is associative. But A @ B and B @ A are usually different matrices, so in each round the piece from the left (`p[:-step]`) must stay on the left. The test compares the result with multiplying one by one from the left, and the Fibonacci test checks it by hand.
*Why not the others:* A: square matrices are needed for the products to fit, but that says nothing about order. B: NumPy's speed has nothing to do with whether the math allows regrouping. D: for most matrices the order matters; for rotations of the plane it happens not to, which is why the test with random matrices matters.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Count the subarrays whose sum equals k.

- **Restate and clarify:** "I count the contiguous (made of neighbours), non-empty subarrays whose sum is exactly k." Ask: can the numbers be negative or zero (it decides the algorithm)? Count or list them? How big is n?
- **Brute force:** for each start, extend the end and keep a running total: O(n²) time, O(1) memory. (Recomputing each sum from scratch would be O(n³).)
- **Better:** with **prefix sums** P, the subarray i..j − 1 has the sum P[j] − P[i]. It equals k exactly when an earlier prefix sum equals P[j] − k. Walk once and keep a **hash map** from each prefix sum seen to its count:

```python
from collections import Counter


def subarray_sum(nums, k):
    seen = Counter({0: 1})  # the empty prefix, so subarrays starting at 0 are found
    total = count = 0
    for x in nums:
        total += x
        count += seen[total - k]  # look up first ...
        seen[total] += 1  # ... then store, so k = 0 never counts an empty subarray
    return count
```

- **Walk through:** `[1, 2, 3]`, k = 3: prefix sums 1, 3, 6; at 3 the lookup 0 finds the start (`[1, 2]`); at 6 the lookup 3 finds the earlier 3 (`[3]`): 2.
- **Cost:** O(n) time on average, O(n) extra memory.
- **Our numbers:** 43,200 numbers: two loops 50 s, the hash map 11.5 ms; a million numbers 279 ms.

#### 2. Why not a sliding window? When is it the better choice?

- **The window's fact:** with only positive numbers, extending the window increases the sum and shrinking it decreases the sum, so for each right end at most one window has the sum k, and two pointers find it in O(n) time and **O(1) memory**.
- **What breaks it:** zeros and negative numbers. `[1, −1, 1]` with k = 1 has 3 subarrays; the window finds 2. `[0, 0]` with k = 0 has 3; the window finds 2. On our data with changes from −3 to 3: 3 found instead of 18,082.
- **When to use it:** all numbers positive (lengths, prices, counts of events), or a different question whose condition only gets worse as the window grows (the longest substring without repeated letters). Then it beats the hash map on memory.

#### 3. Return the product of all numbers except the current one, in O(n), without division. Then with O(1) extra space.

- **Brute force:** for each i, multiply all the others: O(n²).
- **Why not divide:** a zero breaks it (and needs special cases: one zero, two zeros); with numbers with a decimal point the result drifts; and it is forbidden.
- **Idea:** answer[i] = (product of everything left of i) × (product of everything right of i), two **exclusive running products**:

```python
def product_except_self(nums):
    n = len(nums)
    out = [1] * n
    left = 1
    for i in range(n):  # out[i] = product of nums[0 .. i-1]
        out[i] = left
        left *= nums[i]
    right = 1
    for i in range(n - 1, -1, -1):  # multiply in the product of nums[i+1 .. n-1]
        out[i] *= right
        right *= nums[i]
    return out
```

- **Cost:** O(n) time; **O(1) extra space**, because the output list does not count and only `left` and `right` are stored.
- **Edge cases:** one zero (only its position is non-zero), two zeros (all zero), one element (`[5]` → `[1]`, the empty product), negative numbers. In Java or C++, products can **overflow** fixed-size integers (grow past the largest number the type can hold); Python's whole numbers have no limit.
- **Our numbers:** a million numbers in 104 ms in Python, 12 ms with NumPy's `cumprod` from both sides; two loops already took 3 s at 8,000.

#### 4. Your solution is O(n²). Can you make it faster?

- **Name what the inner loop repeats.** Recomputing sums of ranges → **prefix sums**. Searching for a complementary value → a **hash map**. Searching sorted data → **two pointers** or **binary search**. A window whose condition is monotonic (only gets worse as it grows) → a **sliding window**. "Everything except one" → products or sums from both sides. Repeated "best so far" → a running max or min.
- **State the new complexity, time and space,** and what you trade: the hash map spends O(n) memory to save a factor of n in time.
- **Check the lower bound:** if the output itself has about n² items (listing all pairs or all subarrays), O(n²) is the best possible, because writing them out takes that long; counting them may still be O(n).
- **Prove it with a measurement if you can:** two loops grew four times per doubling, the hash map twice; on 43,200 numbers, 50 s against 11.5 ms.
- **The same in other tools:** a correlated subquery or self-join in SQL replaced by a window function; a Python loop replaced by a NumPy expression.

#### 5. Compute all the prefix products of a list of matrices, in parallel.

- **Sequentially:** running = running @ M_i, n − 1 products, but each waits for the one before it.
- **Why it can be parallel:** matrix multiplication is **associative**, so the product can be regrouped. **Hillis-Steele scan:** for step s = 1, 2, 4, ..., every i ≥ s at once sets P[i] = P[i − s] @ P[i]. After log₂ n rounds (rounded up) every P[i] = M₀ @ ... @ M_i. About n log₂ n products in all. **Blelloch's scan** (one pass up a tree of partial products and one pass down) needs about 2n products in about 2 log₂ n rounds: **work-efficient** (no more operations than the one-by-one way, up to a constant factor).
- **The catch:** it is not **commutative**, so the left operand must always be the earlier piece; mixing the order gives a different product.

```python
import numpy as np


def matrix_prefix_products(mats):  # mats: shape (n, d, d)
    p = mats.copy()
    step = 1
    while step < len(p):
        p[step:] = p[:-step] @ p[step:]  # the earlier piece stays on the left
        step *= 2
    return p
```

- **Why it matters:** any linear recurrence h_t = a_t h_(t−1) + b_t is a product of 2 × 2 (or d × d) matrices, so it can be computed by a scan in about log₂ n rounds on a GPU (graphics card). State-space models (sequence models that update a hidden state at each step) such as Mamba (Gu and Dao, 2023) use a parallel scan for this; Fibonacci numbers are the classroom example.
- **Our numbers, and the honest part:** on one CPU the rounds lose, because they do more work: 100,000 rotation matrices took 309 ms in 17 rounds against 181 ms one by one, and the 20-round scan of a million numbers 36 ms against 1.7 ms for `np.cumsum`. The scan wins when thousands of cores run each round at once.

### Answers: practice

Gaps 1 to 4:

```python
# 1. prefix_sums
    for number in numbers:
        sums.append(sums[-1] + number)

# 2. count_subarrays_k
    seen = Counter({0: 1})
    total = 0
    for number in numbers:
        total += number
        count += seen[total - k]
        seen[total] += 1

# 3. product_except_self
    left = 1
    for i in range(n):
        out[i] = left
        left *= numbers[i]
    right = 1
    for i in range(n - 1, -1, -1):
        out[i] *= right
        right *= numbers[i]

# 4. scan_sums (in place of the break line, inside the while loop)
        x[step:] = x[step:] + x[:-step]
        step *= 2
        rounds += 1
```

With these lines, `uv run pytest gym/052-drill-running-totals` says `15 passed`.

Notes:

- In 1, `itertools.accumulate` would do it in one line (`return [0, *accumulate(numbers)]`); the gap asks for the loop because the interviewer asks for it.
- In 2, `seen = Counter()` followed by `seen[0] = 1` is the same as `Counter({0: 1})`. A plain dictionary works too: `count += seen.get(total - k, 0)` and `seen[total] = seen.get(total, 0) + 1`.
- In 3, the two passes can be merged into one loop that fills `out[i]` from the left and `out[n - 1 - i]` from the right at the same time; it is shorter but easier to get wrong.
- In 4, `x[step:] += x[:-step]` also works in NumPy: when the two sides of an operation share memory, NumPy copies first (it has done so since version 1.13; this server has NumPy 2.5). A Python loop `for i in range(step, n): x[i] += x[i - step]` does **not** work: it walks left to right, and `x[i - step]` may already have been changed in the same round. Walking from right to left would fix it, but then it is no longer one NumPy line.

---

<!-- nav:start -->
**Previous:** [051 · Broadcasting: math without loops](051-broadcasting-math-without-loops.md) · **Next:** [053 · Slopes: the derivative](053-slopes-the-derivative.md) · [Phase 05: Numbers, vectors and gradients](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 2 iterations)
<!-- nav:end -->
