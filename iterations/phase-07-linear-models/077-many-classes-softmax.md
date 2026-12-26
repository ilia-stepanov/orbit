# 077 · Many classes: softmax

`ML` · `Scratch` · [Phase 07: Lines and curves: linear models by hand](README.md) · 30 minutes

**Goal:** go from "yes or no" to "one of many": which of the shop's ten biggest product categories is this product? Write softmax, the function that turns ten scores into ten probabilities, break it on purpose with large numbers (it returns "not a number" for scores of 1,000, and in float32 already for 100), repair it with the standard trick, and write the cross-entropy loss and its gradient P − Y straight from the scores. Train your own softmax regression on 16,962 products, check it against scikit-learn with the penalty switched off (the same category for all 3,783 test products), and read honestly what it can and cannot do: 29.76% right against 14.54% for always guessing the most common category.

**You will learn:** one score per class and what softmax does with them, read out loud and worked by hand; why e to the power 1,000 breaks a computer, where float64 and float32 overflow (709.78 and 88.72) and underflow, and how many rows of random scores the naive formula ruins as the scores grow, measured; the max trick, why it changes nothing in the answer, and what it costs in time; log-sum-exp and log-softmax, which keep the logarithm of a probability too small to store; the one-hot vector and the cross-entropy for many classes, computed from the scores with no clip; its gradient, P − Y, derived in two lines and worked for three classes, then Xᵀ (P − Y) ÷ n for the weights; why softmax with two classes is exactly the sigmoid of 'Logistic regression by hand'; how big a learning rate the walk can take; why many weight tables give the same model, and which one both we and scikit-learn land on; and the answer to "implement a numerically stable softmax".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Logistic regression, score, sigmoid:** a yes/no model; its score z = b + w · x is any number, and the sigmoid σ(z) = 1 ÷ (1 + e^(−z)) squeezes it into a probability between 0 and 1 ('Logistic regression by hand').
- **Log loss (cross-entropy), its gradient:** the average of −ln of the probability given to what really happened; its gradient is Xᵀ (p − y) ÷ n, where X is the table of inputs with a column of ones in front ('Logistic regression by hand').
- **e and ln:** e is a fixed number, about 2.718; e^z ("e to the power z") is 7.39 for z = 2 and 1 for z = 0; ln, the natural logarithm, undoes it: ln(e^z) = z, and ln(1) = 0.
- **Overflow, float64, float32:** NumPy's usual decimal numbers, float64, take 8 bytes and keep about 16 digits; float32 takes 4 bytes and keeps about 7 ('Broadcasting: math without loops'). A number that grows past the largest one the format can hold **overflows** and becomes "infinity" ('Logistic regression by hand').
- **Gradient descent, learning rate, standardize:** walking downhill by steps of −η × gradient (η, eta, is the learning rate); standardizing turns each value into (value − training average) ÷ training spread ('Linear regression by gradient descent').
- **Shape, axis, keepdims:** a table of n rows and K columns has shape (n, K); `max(axis=1)` takes the largest number of each row, and `keepdims=True` keeps the result as a column so that it lines up with the table ('Matrices: tables that transform', 'Broadcasting: math without loops').
- **Accuracy, baseline:** accuracy is the share of predictions that are right; a baseline is the do-nothing guess a model must beat ('The first prediction').
- **NumPy, pytest, scikit-learn, SciPy, PyTorch:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests; scikit-learn is the well-known library of ready-made models; SciPy is a library of math tools; PyTorch is the library for neural networks, used here on the processor only.

> **From Priya, head of the shop:** Sellers put their products into the wrong category, or into none: 610 products in our catalogue have no category at all, and a shopper who browses "toys" never sees them. Before we pay for a big model that reads photos and titles, I want to know how far the plain numbers we already store go: can a model pick one of our ten biggest categories from a product's weight, size and listing? Give me the honest number, and show me how one model chooses among many answers instead of two.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill three gaps, run them, run the full measurement on the shop | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'Logistic regression by hand', the yes/no model this page grows into a model of many classes; two from 'Linear regression by gradient descent', whose walk and scaling it reuses; one each from 'Slopes: the derivative', 'Matrices: tables that transform' and 'Broadcasting: math without loops', the math under the new formulas. Two come from further back: the shape of a loss in 'Batches, noise and bumpy ground', and NULL in joins in 'NULL: the value that is not there' (the shop's data of this page passes through such a join). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 077` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **score** is the straight-line number b + w · x of a model; the **sigmoid** turns it into a probability; a **gradient** is the list of slopes of a function, one per input; the **learning rate** η is the size of a step of gradient descent.

**1.** *(review: 'Logistic regression by hand')* The safe sigmoid of that page computes only e^(−|z|) (|z| is z without its sign), and then picks 1 ÷ (1 + e^(−z)) or e^z ÷ (1 + e^z) by the sign of z. Why e^(−|z|)?

- A. It is faster than e^z, because NumPy computes negative powers in fewer steps
- B. It makes the sigmoid of a negative score come out negative
- C. It rounds every probability to 15 digits, which scikit-learn needs
- D. It is between 0 and 1 for any score, so it can never overflow, whatever the size of z

**Your answer:**

**2.** *(review: 'Logistic regression by hand')* That page found that rates up to 8 ÷ (the steepest steepness of the inputs) are safe for the log loss, against 1 ÷ steepest for the squared error of a line. Where does the 8 come from?

- A. From the 8 bytes of a float64 number
- B. The sigmoid's slope p (1 − p) is at most 0.25, so the log loss bends at most an eighth as much as the squared error, whose slope carries a factor 2
- C. From the four orders of the worked example, counted twice
- D. scikit-learn's solver takes 8 small steps for each one of ours

**Your answer:**

**3.** *(review: 'Logistic regression by hand')* σ(2) = 0.881. What is σ(−2)?

- A. −0.881
- B. 0.0
- C. 0.119
- D. 0.5

**Your answer:**

**4.** *(review: 'Linear regression by gradient descent')* For the squared error of a line, the largest learning rate that does not fly away is 1 ÷ (the steepness of the steepest direction of the bowl). If the steepest steepness is 2.5, what is that rate?

- A. 0.4
- B. 1.0
- C. 2.5
- D. 6.25

**Your answer:**

**5.** *(review: 'Linear regression by gradient descent')* A line learned on a standardized input has the bias b′ = 11 and the weight −2.5 per unit of the original input (already divided by the spread). The training average of the input is 2. With b = b′ − Σ (weight × average), what is the bias in the original units?

- A. 6
- B. 8.5
- C. 11
- D. 16

**Your answer:**

**6.** *(review: 'Batches, noise and bumpy ground')* What does it mean that a loss is **convex**?

- A. It is always smaller than 1
- B. It has one valley and no false bottoms: a walk downhill cannot get stuck in a wrong dip
- C. It goes up and down many times, like a wave
- D. Its gradient is the same everywhere

**Your answer:**

**7.** *(review: 'Slopes: the derivative')* What is the gradient of f(x, y) = x × y at the point (2, 3)? (A **partial derivative** is the slope along one input with the others held still.)

- A. (2, 3)
- B. (3, 2)
- C. (6, 6)
- D. (5, 5)

**Your answer:**

**8.** *(review: 'Matrices: tables that transform')* A table X has 16,962 rows and 8 columns. It is multiplied by a table W of 8 rows and 10 columns: X @ W. What shape does the result have?

- A. (8, 10)
- B. (16962, 8)
- C. (16962, 10)
- D. None: NumPy stops with an error, because 16,962 is not 10

**Your answer:**

**9.** *(review: 'Broadcasting: math without loops')* `table` has shape (32949, 4). `table - table.mean(axis=0)` works without `keepdims=True`. Why?

- A. NumPy adds `keepdims=True` by itself when it sees a mean
- B. The mean over axis 0 is one number, which can be subtracted from anything
- C. The mean has shape (4,), which lines up with (32949, 4) from the right as (1, 4) and is reused for every row
- D. It does not work: it subtracts each row's mean, not each column's

**Your answer:**

**10.** *(review: 'NULL: the value that is not there')* `products JOIN category_translation ON t.product_category_name = p.product_category_name` gives 32,328 rows for the 32,951 products. Where are the other 623?

- A. They are the 610 products without a category (NULL) and the 13 with an untranslated one: a row with a NULL key never finds a partner in a join
- B. PostgreSQL drops rows at random when a join is large
- C. They are products that were never sold
- D. They are duplicates that the join merged

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

From two answers to many, softmax, how it breaks and how to repair it, log-sum-exp, the cross-entropy and its gradient, two classes as a special case, the walk, and the model on the shop's ten categories. Every new word is explained the first time it appears. Every number about the shop and every timing comes from [`ten_categories.py`](../../labs/077-many-classes-softmax/ten_categories.py) (practice step 3), run on this server; the times are medians of three runs, listed in [`results.md`](../../labs/077-many-classes-softmax/results.md).

### 1. From two answers to ten

'Logistic regression by hand' answered one yes/no question: "will this order be late?". It computed one **score**, z = b + w · x, and the sigmoid turned it into the probability of "yes"; "no" got the rest, 1 − p. Priya's question has ten answers: is this product in `bed_bath_table`, `sports_leisure`, `furniture_decor`, `health_beauty`, `housewares`, `auto`, `computers_accessories`, `toys`, `watches_gifts` or `telephony` (the shop's ten categories with the most products)? Each possible answer is called a **class**, and the number of classes is K, here 10.

The step up is small. Give **every class its own score**, each with its own bias and its own weights:

> z_k = b_k + w_k · x,  for k = 1, ..., K

Read it as "the score of class k is the bias of class k plus the weights of class k dotted with the inputs". A product gets K scores, one per category. The higher a class's score, the more the model favours that class. These raw scores are also called **logits**, the word 'Tokens and generation' used for the scores a language model gives to every possible next token. The last step of a language model is exactly such a model, with K = 151,936 classes, one per token.

With X, the table of inputs with a column of ones in front (n rows, d + 1 columns), and W, a table with one column per class ((d + 1) rows, K columns; its first row holds the K biases), all the scores of all the products are one matrix product:

> Z = X W

Read it as "the table of scores is X times W". By the shape rule of 'Matrices: tables that transform', (n × (d + 1)) times ((d + 1) × K) gives (n × K): one row of K scores per product. On the shop: 16,962 products, 7 numbers plus the column of ones, 10 categories: (16962 × 8) times (8 × 10) gives (16962 × 10).

To pick a class, the largest score is enough. But scores are not probabilities: they can be negative, they do not add up to anything, and "telephony has a score of 1.3" says nothing about how sure the model is. Training needs probabilities, because the loss of part 5 measures the probability given to the right class. Softmax makes them.

### 2. Softmax: scores into probabilities

> p_k = e^(z_k) ÷ (e^(z_1) + e^(z_2) + ... + e^(z_K))

Read it as "the probability of class k is e to the power of its score, divided by the sum of e to the power of every score". This is **softmax**. Two things happen: e^ turns every score into a positive number (e^z is above 0 for any z, and grows fast), and the division makes the K numbers add up to 1.

**Worked example.** Three classes with the scores (2, 1, 0.1):

| Class | Score z | e^z | p = e^z ÷ 11.2125 |
|---|---|---|---|
| 1 | 2 | 7.3891 | **0.6590** |
| 2 | 1 | 2.7183 | **0.2424** |
| 3 | 0.1 | 1.1052 | **0.0986** |
| **Sum** | | 11.2125 | 1.0000 |

The largest score gets the largest probability, the order of the scores is kept, and every probability is between 0 and 1. A score 1 higher than another always means e ≈ 2.718 times the probability: 0.6590 ÷ 0.2424 = 2.718.

Why the name? `max` would give the largest class everything and the others nothing: (1, 0, 0). Softmax is a "soft" version of it: the favourite gets the most, the others keep a share that depends on how far behind they are. Dividing all the scores by a **temperature** before softmax, as in 'Tokens and generation', makes it harder (small temperature: almost all to the favourite) or softer (large temperature: closer to equal shares).

**One property matters for everything that follows: adding the same number to every score changes nothing.** Add c to every score: each e^(z_k + c) is e^(z_k) × e^c, and the factor e^c sits in the top and in every term of the bottom, so it cancels. The scores (1000, 1001, 1002) give exactly the same probabilities as (0, 1, 2): **0.0900, 0.2447, 0.6652**. On paper, that is. Part 3 shows what a computer does with them.

### 3. Breaking it with large numbers, and the repair

'Logistic regression by hand' showed that e^z **overflows** in float64 when z passes about 709: the result is larger than the largest float64 (about 1.8 × 10³⁰⁸) and becomes `inf` (infinity). The same happens at the other end: e^z for very negative z is smaller than the smallest number float64 can hold, and becomes exactly 0. That is called **underflow**. The limits, printed by the lab (practice step 3, part 1), are the logarithms of the largest and smallest numbers of each format:

| | e^z overflows to inf above | e^z underflows to 0 below |
|---|---|---|
| float64 (8 bytes) | z = 709.78 | z = −744.44 |
| float32 (4 bytes, the usual format of neural networks) | z = **88.72** | z = −103.28 |

Now feed the formula of part 2, written as it stands, our `softmax_naive()`:

| Scores | Format | Naive softmax | What happened |
|---|---|---|---|
| (1000, 1001, 1002) | float64 | **nan, nan, nan** | every e^z is inf, and inf ÷ inf is **nan** ("not a number") |
| (−1000, −1001, −1002) | float64 | **nan, nan, nan** | every e^z is 0, and 0 ÷ 0 is nan |
| (100, 101, 102) | float64 | 0.0900, 0.2447, 0.6652 | fine: e^102 is about 2 × 10⁴⁴, far below the limit |
| (100, 101, 102) | float32 | **nan, nan, nan** | e^100 is above float32's limit at 88.72 |

No error stops the program. NumPy prints a warning, the nan flows into the loss, the loss into the gradient, the gradient into every weight, and the model is ruined from that step on. Are scores of 100 realistic? A model with many inputs and large weights, or one that is training badly, produces them easily, and float32 breaks at 89. We measured how often, on 10,000 rows of 10 random scores (a bell curve around 0 with the given spread):

| Scores spread by | Rows broken in float32 | Rows broken in float64 |
|---|---|---|
| 10 | 0.00% | 0.00% |
| 30 | 1.64% | 0.00% |
| 100 | **87.11%** | 0.00% |
| 300 | **99.23%** | 8.56% |

**The repair: subtract the largest score first.** Part 2 showed that adding a number to every score changes nothing, and subtracting is adding a negative number. So subtract the row's largest score, m:

> p_k = e^(z_k − m) ÷ Σ_j e^(z_j − m),  where m = the largest of the scores

Read it as "the probability of class k is e to the power of its score minus the largest score, divided by the sum of the same for every class" (Σ, the Greek capital sigma, means "add up over all j"). The answer is the same, and two dangers are gone. After the shift the largest score is exactly 0, so every e^ is between 0 and 1 and **nothing can overflow**. And the largest one is e⁰ = 1, so the bottom is at least 1 and **can never be 0**: no 0 ÷ 0. Worked: (1000, 1001, 1002) minus 1002 is (−2, −1, 0); e^ gives 0.1353, 0.3679 and 1; their sum is 1.5032; the probabilities are 0.0900, 0.2447, 0.6652, the right answer. Small scores that underflow to 0 after the shift do no harm: their probability really is smaller than anything float64 can hold. The safe version gave no inf and no nan in any row of the table above, in either format, and it equals SciPy's `softmax` to 12 digits for scores up to ±1,000 (practice step 4).

In NumPy, for a table of scores with one row per example, it is two lines, and the `keepdims=True` of 'Broadcasting: math without loops' is what makes the subtraction work row by row:

```python
e = np.exp(z - z.max(axis=1, keepdims=True))  # (n, K) minus (n, 1): each row its own max
p = e / e.sum(axis=1, keepdims=True)  # each row divided by its own sum
```

**What it costs.** One more pass over the numbers: for 100,000 rows of 10 scores, the naive version took **12.70 ms** and the safe one **19.13 ms** (median of three runs). About half as much again, for a function that never breaks. Libraries pay it too: SciPy's `softmax` is these same two lines (its source subtracts `x_max` first).

### 4. Log-sum-exp: the logarithm of a probability too small to store

Losses need the logarithm of a probability, ln(p), not p itself (part 5). Take the scores (0, −800). The second probability is e^(−800) ÷ (1 + e^(−800)), about 4 × 10⁻³⁴⁸. That is below float64's smallest number (about 5 × 10⁻³²⁴), so even the safe softmax returns exactly **0** for it, and ln(0) = **−inf**. Yet its logarithm is a plain, ordinary number: about −800. The trick is never to compute the probability at all. Take the logarithm of softmax on paper:

> ln p_k = z_k − ln(e^(z_1) + ... + e^(z_K))

Read it as "the log of the probability of class k is its score minus the log of the sum of e to the power of every score". The second part has its own name, **log-sum-exp**, and it is computed with the same shift as part 3:

> logsumexp(z) = m + ln(Σ_j e^(z_j − m)),  m = the largest score

Read it as "log-sum-exp is the largest score plus the log of the sum of e to the power of each score minus the largest". It cannot overflow (every e^ is at most 1), and the sum is at least 1, so the logarithm is never −inf. **Worked:** logsumexp(1000, 1001, 1002) = 1002 + ln(0.1353 + 0.3679 + 1) = 1002 + ln(1.5032) = **1002.4076**, where e^1000 alone would be inf. For (0, −800): m = 0, logsumexp = 0 + ln(1 + e^(−800)) = ln(1) = 0 (e^(−800) underflows to 0 here, harmlessly), so ln p₂ = −800 − 0 = **−800**.

The function z − logsumexp(z) is called **log-softmax**. Measured (part 1 of the lab): `np.log(softmax([0, -800]))` gives [0.0, **−inf**], `log_softmax([0, -800])` gives [0.0, **−800.0**]. A side remark: log-sum-exp is also a "soft" maximum: logsumexp(1000, 1001, 1002) = 1002.41, a little above the largest score, 1002.

### 5. The cross-entropy for many classes

The right answer of a product is written as a **one-hot vector**: a row of K numbers, all 0 except a 1 at the right class. Among the three classes of part 2, class 1 is (1, 0, 0) and class 3 is (0, 0, 1). It is the label of 'Logistic regression by hand' (1 = late, 0 = on time) grown to K places; Y is the table of the one-hot rows of all the products. The loss is the one of that page, **minus the log of the probability given to what really happened**:

> loss = −Σ_k y_k × ln(p_k) = −ln(p_right)

Read it as "the loss of one example is minus the sum, over the classes, of y_k times the log of p_k". Only one y_k is 1, so the sum keeps one term: minus the log of the probability of the right class. This is the **cross-entropy**; 'Logistic regression by hand' called its two-class form the log loss. With part 4, it can be computed straight from the scores, without ever forming a probability:

> loss = logsumexp(z) − z_right

Read it as "the loss is log-sum-exp of the scores minus the score of the right class". **Worked**, with the scores (2, 1, 0.1): logsumexp = ln(7.3891 + 2.7183 + 1.1052) = ln(11.2125) = 2.4170. If the right class is the first, the loss is 2.4170 − 2 = **0.4170**, which is −ln(0.6590). If the right class is the third, 2.4170 − 0.1 = **2.3170**, which is −ln(0.0986): the model gave the truth only 10%, and pays more. The model's loss is the average over all examples. At the start of training, when every weight is 0, every probability is 1 ÷ K and every example costs ln(K): for the shop's ten categories, ln(10) = **2.3026**, exactly what the lab printed at W = 0.

**No clip.** 'Logistic regression by hand' had to clip its probabilities into [ε, 1 − ε] (ε, epsilon, a tiny number) because σ(37) rounds to exactly 1 and ln(0) is −inf. Computed from the scores, the loss needs no clip: for the scores (0, −800) with the second class right, the naive −ln(softmax) gives **inf**, and logsumexp − z_right gives **800.0**, the true price of being that sure and that wrong.

This is why libraries want **scores, not probabilities**. PyTorch's `torch.nn.functional.cross_entropy` takes the raw scores ("unnormalized logits", in its documentation) and the class numbers, and computes log-softmax inside. Applying softmax yourself first and passing probabilities in is a classic bug: the function then applies softmax a second time and trains on the wrong loss, without any error. Our `cross_entropy()` equals PyTorch's to 12 digits (practice step 4).

### 6. The gradient: probability minus truth

The walk needs the slope of the loss along every score. With the form of part 5, loss = logsumexp(z) − z_right, it takes two observations:

1. **The slope of log-sum-exp along z_k is p_k.** The slope of ln(u) is 1 ÷ u, and the slope of e^(z_k) along z_k is e^(z_k) itself (e^z is the one function whose slope is itself). By the chain rule of 'Slopes: the derivative': (1 ÷ Σ e^z) × e^(z_k) = e^(z_k) ÷ Σ e^z, which is the softmax probability p_k.
2. **The slope of −z_right along z_k** is −1 for the right class and 0 for every other class: −y_k, with y the one-hot vector.

> slope of the loss along z_k = p_k − y_k

Read it as "the slope of the loss along the score of class k is the probability of class k minus the truth for class k". For all classes at once: **p − y**, probability minus truth. It is the p − y of 'Logistic regression by hand', now with one entry per class.

**Worked example.** The scores (2, 1, 0.1), right class 1:

| Class | p | y (one-hot) | p − y | Reading |
|---|---|---|---|---|
| 1 (right) | 0.6590 | 1 | **−0.3410** | negative: raising this score lowers the loss, so the step raises it |
| 2 | 0.2424 | 0 | **0.2424** | positive: the step lowers this score |
| 3 | 0.0986 | 0 | **0.0986** | positive, smaller: this class already has little |
| **Sum** | 1 | 1 | **0** | |

The gradient check of 'Slopes: the derivative' (nudge each score, measure the change of the loss) agrees with a relative error of **3.3e-11**. The long way gives the same: the slope of p_i along z_j is p_i × (1 − p_j) when i = j and −p_i × p_j otherwise (a K × K table of slopes, the softmax's **Jacobian**), times the slope of −ln(p_right) along each p; the lab computes it and prints (−0.341, 0.2424, 0.0986) again. The short way skips the table, because the right class's 1 ÷ p cancels against the p in softmax's slope, like the p (1 − p) that cancelled in 'Logistic regression by hand'.

The entries of p − y always add up to 0 (the probabilities add up to 1, and so does the one-hot row). Keep that in mind for part 7.

**Along the weights.** The score of example i for class k is z_ik = Σ_j x_ij × w_jk, so its slope along w_jk is x_ij. The chain rule multiplies, and the average over the n examples adds:

> ∇loss = Xᵀ (P − Y) ÷ n

Read it as "the gradient of the cross-entropy is X transposed, times the table of probabilities minus the table of one-hot rows, divided by n". The shapes: Xᵀ is ((d + 1) × n), P − Y is (n × K), and the product is ((d + 1) × K), the shape of W: one slope per weight. In NumPy, `xb.T @ (softmax(xb @ w) - one_hot(labels, K)) / n`. **Worked** for one product with x = (1, 2) (the 1 for the bias, one input of 2), three classes, W = 0 and the right class 1: P = (1/3, 1/3, 1/3), P − Y = (−2/3, 1/3, 1/3), and Xᵀ (P − Y) is the column (1, 2) times that row: **[[−0.667, 0.333, 0.333], [−1.333, 0.667, 0.667]]**. On the shop's 16,962 products the formula agrees with nudging to **4.7e-10** at W = 0 and 3.0e-10 at random weights, and one gradient takes **4.50 ms**.

### 7. Two classes: softmax is the sigmoid

With two classes, the probability of the second is

> p₂ = e^(z₂) ÷ (e^(z₁) + e^(z₂)) = 1 ÷ (1 + e^(z₁ − z₂)) = σ(z₂ − z₁)

Read it as "with two classes, the probability of class 2 is the sigmoid of its score minus the score of class 1" (divide the top and the bottom by e^(z₂) to get the middle form). **Worked:** softmax(0.5, 2.0) = (0.1824, **0.8176**), and σ(2.0 − 0.5) = σ(1.5) = 1 ÷ (1 + e^(−1.5)) = 1 ÷ 1.2231 = **0.8176**. Only the difference of the two scores matters, and the cross-entropy becomes the log loss. Logistic regression is softmax regression with two classes.

The lab trained our `SoftmaxRegression` with two classes on the four made-up orders of 'Logistic regression by hand' (0.5, 1, 1.5 and 2 thousand km; late = 0, 1, 0, 1). It took 10 steps at η = 4 and gave the biases (1.1352, **−1.1352**) and the weights per thousand km (−0.9082, **0.9082**). The differences, class "late" minus class "on time", are −2.2705 and 1.8164: exactly that page's model, z = −2.2705 + 1.8164 × x, with the same probabilities (0.2039, 0.3884, 0.6116, 0.7961).

**Why halves, with opposite signs?** Part 2 said that adding the same number to every score changes nothing. So adding the same number to the weights of every class, for one input, changes no probability: (−0.9082, 0.9082) and (0, 1.8164) and (100, 101.8164) are the same model. Without a penalty, many weight tables are equally good. Which one does the walk land on? It starts at W = 0, and each step subtracts η × Xᵀ (P − Y) ÷ n, whose rows add up to 0 because each row of P − Y does (part 6). So the K weights of every input start at a sum of 0 and keep it: the walk always lands on the one solution whose rows add up to 0. scikit-learn's solver, also started at 0, lands on the same one: on the shop, the rows of both tables added up to 0 within 9.3e-15 and 2.4e-15, and that is why their weights can be compared number by number.

### 8. Training: the same walk, a bigger table

Training is the loop of 'Gradient descent by hand', now on a table of weights:

> W ← W − η × Xᵀ (P − Y) ÷ n

Read it as "replace the weights by the weights minus the learning rate times the gradient of the cross-entropy". Our `SoftmaxRegression` does what `LogisticRegression` of 'Logistic regression by hand' did: it standardizes the inputs with the same `Standardizer` (averages and spreads of the training rows only), starts at W = 0 (every class 1 ÷ K), walks with the same `gradient_descent()` (it works on a table as well as on a list: the length of the gradient is the square root of the sum of all its squares) until that length is at most 1e-6, and turns each class's column of weights back into the original units with the same formula. The cross-entropy of softmax regression is convex, like the log loss: one valley, no false bottom.

**How big a step?** 'Linear regression by gradient descent' measured the steepness of the inputs, the largest stretch of Xᵀ X ÷ n. For the cross-entropy, the bend of the loss along the scores of one example is the table diag(p) − p pᵀ (the Jacobian of part 6), whose largest stretch is never above 1/2, and is exactly 1/K at the start, when every p is 1/K. That gives two limits for the learning rate: **4 ÷ steepest** is safe everywhere, and **2K ÷ steepest** is safe at the start only. On the shop's standardized inputs the steepest steepness is 2.4049, so the limits are 4 ÷ 2.4049 = **1.66** and 20 ÷ 2.4049 = **8.32**. Measured (at most 2,000 steps):

| Learning rate η | 2 | 4 | 8 |
|---|---|---|---|
| Steps to the bottom | 1,318 | **656** | never (2,000 steps) |
| Training cross-entropy | 1.877086 | 1.877086 | 2.018238 |

η = 8 is below the start limit and still never settles: as the walk moves, the probabilities leave 1/10, and the bowl gets steeper, not flatter (the opposite of 'Logistic regression by hand', where the bowl flattened near the bottom). η = 4, above the always-safe 1.66, worked; this page uses it. (`SoftmaxRegression` uses η = 1 by default.)

### 9. Ten categories on the shop

**The data.** The shop's `products` table (Olist's public Brazilian e-commerce data, whose size, license and source were confirmed in 'Meet the data: load the shop into Postgres') has 32,951 products. The ten categories with the most products hold 20,745 of them; `category_translation` gives their English names. Every product has seven numbers: weight in grams, length, height and width in cm, the number of photos, and the lengths of its name and of its description (in characters; the shop's columns spell it "lenght"). None of the 20,745 misses one. They are the only inputs: no title text, no photo, no price.

**The inputs: logarithms, then standardized.** Weights go from a few grams to 30 kg and more: a long tail, where a few heavy products sit many spreads away from the average. We take ln(1 + value) of each number first (`np.log1p`, the "1 +" keeps a 0 from becoming −inf), which squeezes the tail, then standardize. On the raw numbers the walk had not reached flat ground after 2,000 steps; on the logarithms it did in 656. The accuracy was the same either way (29.76%), so the logarithm is there for the walk, not for the result.

**The split: by time.** Products have no date of their own, so each product gets the day it was **first sold** (its earliest order). Products first sold before 1 June 2018 train the model (16,962), the others are the exam (3,783): the cut of 'The first model, end to end'. Why not a random split? The model would be used on new products that sellers list later, and the shop's mix changes over time: `housewares` was 10.16% of the training products and 16.18% of the test ones, `health_beauty` went from 10.84% to 16.02%, `sports_leisure` fell from 14.51% to 10.71%. A random split hides that change; a split by time shows the model the future it will meet.

**The baseline.** Always guess the most common training category, `bed_bath_table`: right for **14.54%** of the test products (550 of 3,783). With ten classes, a model that guessed at random would be right about 10% of the time.

**The model.** Our softmax regression (η = 4, 656 steps) gets **29.76%** of the test products right (1,126 of 3,783): about twice the baseline. Its test cross-entropy is 1.9454, against ln(10) = 2.3026 for "every category 10%". scikit-learn's `LogisticRegression` with ten classes minimizes the same multinomial cross-entropy (its `help()` in version 1.10: "For multiclass problems (whenever n_classes >= 3), all solvers except 'liblinear' optimize the (penalized) multinomial loss"). It regularizes by default (`alpha=1.0`, a penalty on large weights), so the comparison sets **`alpha=0`**, "equivalent to unpenalized logistic regression" in the same help text:

| | Ours (η = 4) | scikit-learn, alpha=0 |
|---|---|---|
| Test accuracy | 29.76% | 29.76% |
| Test cross-entropy | 1.9454 | 1.9454 |
| Same category picked | all 3,783 test products | |
| Largest difference | scaled weights 2.6e-4, test probabilities 5.3e-5 | |
| Time to train | 5.75 s (656 steps) | 495 ms (63 rounds of its solver, lbfgs) |

The same model, found about 12 times more slowly, for the reason of 'Logistic regression by hand': our plain steps against a solver that also uses how the slope changes.

**What it mixes up.** The most common mistakes on the test (the **confusion table**: counts of pairs of right category and predicted category):

| Right category | Predicted | Products |
|---|---|---|
| health_beauty | sports_leisure | 145 |
| housewares | bed_bath_table | 140 |
| housewares | sports_leisure | 132 |
| housewares | furniture_decor | 110 |
| furniture_decor | bed_bath_table | 98 |
| auto | sports_leisure | 75 |

And the share of each category it gets right: `bed_bath_table` 66.0%, `telephony` 50.6%, `health_beauty` 46.5%, `furniture_decor` 28.8%, `watches_gifts` 26.4%, `sports_leisure` 24.2%, `housewares` 14.1%, `toys` 9.9%, `computers_accessories` 6.1%, `auto` 3.2%. The categories at the top probably have a more typical size and weight; a car part, a toy and a household tool of the same size and weight cannot be told apart by these numbers. `housewares`, the category that grew most, was predicted only 219 times for its 612 test products.

**The honest reading for Priya.** Twice the baseline, but wrong seven times in ten. Weight, size and the length of a listing say little about what a product *is*. The model is not the point of this page: the mechanics are, and they are the ones every classifier of the course uses. The words of the title and the photo are where the category lives; reading them is the job of later phases. For comparison, a random split (80% of the products, seed 77) gave 30.85% against a baseline of 14.20%: a little higher than the split by time, as expected when the test looks like the training.

### 10. The same idea elsewhere, and layer norm

- **A language model** ('Tokens and generation', 'How a language model works') ends with one score per token, softmax over 151,936 classes, and is trained with exactly this cross-entropy, from the scores.
- **Attention**, softmax(Q Kᵀ ÷ √d) V ('How a language model works'), turns the scores of every row into weights with the same safe softmax. Scores of a masked position are set to −inf, and the max trick still works, because the largest score of the row is finite.
- **The sigmoid of 'Logistic regression by hand'** is softmax with two classes (part 7), and its safe form, e^(−|z|), is the max trick for two scores (0 and z).
- **Layer normalization**, asked together with softmax in interviews, protects the numbers inside a network in a related way. For the vector of one example, x = (x₁, ..., x_d):

> layernorm(x) = γ × (x − mean) ÷ √(variance + ε) + β

Read it as "subtract the example's own mean, divide by the square root of its own variance plus a tiny ε, then scale by γ (gamma) and shift by β (beta)", where γ and β are numbers the network learns (1 and 0 at the start). It is the `Standardizer` of 'Linear regression by gradient descent' turned sideways: that one standardizes each column over the training rows, layer norm standardizes each row over its own numbers. **Worked:** x = (2, 4, 6, 8): mean 5, variance (9 + 1 + 1 + 9) ÷ 4 = 5, √5 = 2.236, so (−1.342, −0.447, 0.447, 1.342). The ε (often 1e-5) is its stability trick: a row of equal numbers has variance 0, and without ε the division would be 0 ÷ 0 = nan. In NumPy: `(x - x.mean(-1, keepdims=True)) / np.sqrt(x.var(-1, keepdims=True) + eps) * gamma + beta`. Its backward pass, and its cousins batch norm and RMSNorm, are written in 'Normalization by hand'.

### Key terms

| Term | Meaning |
|---|---|
| **Class** | One of the possible answers of a model, such as one product category; K is the number of classes |
| **Logit** | A raw score of one class, any number from minus to plus infinity; the higher, the more the model favours the class |
| **Softmax** | p_k = e^(z_k) ÷ Σ e^(z_j): turns K scores into K probabilities between 0 and 1 that add up to 1; softmax(2, 1, 0.1) = (0.659, 0.242, 0.099) |
| **Softmax regression** | A model with one score per class, b_k + w_k · x, turned into probabilities by softmax and trained with the cross-entropy; also called multinomial logistic regression |
| **One-hot vector** | A row of K zeros with a 1 at the right class: class 3 of 4 is (0, 0, 1, 0) |
| **Cross-entropy** | The average of −ln(probability of the right class) = logsumexp(z) − z_right; the log loss for many classes |
| **Numerical stability** | Computing a formula so that rounding, overflow and underflow cannot turn the answer into inf or nan |
| **Overflow** | A number growing past the largest one the format holds and becoming inf: e^z above z = 709.78 in float64, 88.72 in float32 |
| **Underflow** | A positive number shrinking below the smallest one the format holds and becoming exactly 0: e^z below z = −744.44 in float64 |
| **Max trick** | Subtracting each row's largest score before softmax: the probabilities do not change, every e^ is at most 1, and the sum is at least 1 |
| **Log-sum-exp** | ln Σ e^(z_j), computed as m + ln Σ e^(z_j − m) with m the largest score; never overflows |
| **Log-softmax** | z_k − logsumexp(z): the logarithm of each softmax probability, without forming the probability; gives −800 where ln(softmax) gives −inf |
| **Jacobian of softmax** | The K × K table of slopes of each probability along each score: p_i (1 − p_i) on the diagonal, −p_i p_j elsewhere |
| **Confusion table** | Counts of (right class, predicted class) pairs; the off-diagonal ones are the mistakes |
| **Layer normalization** | Standardizing each example's own vector, (x − mean) ÷ √(variance + ε), then a learned scale γ and shift β |

### Common mistakes

- Writing softmax as `np.exp(z) / np.exp(z).sum()`. It gives nan for scores of 1,000 in float64 and of 100 in float32. Subtract each row's maximum first.
- Taking the maximum of the whole table instead of each row's: one row with large scores then pushes every other row into underflow. Use `max(axis=1, keepdims=True)`.
- Forgetting `keepdims=True`: `z - z.max(axis=1)` has shapes (n, K) and (n,), which fails, or, on a square table, silently subtracts the wrong numbers.
- Computing `np.log(softmax(z))` for a loss. A probability that underflows to 0 gives −inf. Use log-softmax, or the cross-entropy from the scores: logsumexp(z) − z_right.
- Passing probabilities to PyTorch's `cross_entropy` (or `nn.CrossEntropyLoss`). It expects raw scores and applies log-softmax itself; softmax twice trains on the wrong loss without an error.
- Comparing the weights of two softmax models number by number without checking which of the equivalent solutions each one landed on. Both ours and scikit-learn's add up to 0 per input; another library may fix one class at 0 instead.
- Comparing with scikit-learn's `LogisticRegression()` at its defaults: it adds a penalty (alpha=1.0). Set `alpha=0` for the plain model, and check the parameter names with `help()`: they changed in version 1.10.
- Reporting an accuracy of 30% for ten classes without the baseline next to it (14.54% here) and without the confusion table: the number alone does not say which classes the model can tell apart.

### Read more

- SciPy documentation, [*scipy.special.softmax*](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.softmax.html) and [*scipy.special.logsumexp*](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.logsumexp.html): the references of our tests.
- PyTorch documentation, [*torch.nn.functional.cross_entropy*](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.cross_entropy.html): its input is "predicted unnormalized logits" (raw scores), and it computes log-softmax inside.
- scikit-learn user guide, [*Logistic regression*](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression), with the multinomial case, and the documentation of [*LogisticRegression*](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html) (`alpha`; multinomial loss for three or more classes).
- Ian Goodfellow, Yoshua Bengio and Aaron Courville, *Deep Learning* (MIT Press, 2016), [chapter 4, *Numerical Computation*](https://www.deeplearningbook.org/contents/numerical.html): overflow and underflow, with softmax and the max trick as the first example.
- Daniel Jurafsky and James H. Martin, *Speech and Language Processing* (3rd edition draft), [chapter 4, *Logistic Regression and Text Classification*](https://web.stanford.edu/~jurafsky/slp3/4.pdf): multinomial logistic regression, the one-hot vector, the cross-entropy and its gradient.
- Wikipedia, [*Softmax function*](https://en.wikipedia.org/wiki/Softmax_function) and [*LogSumExp*](https://en.wikipedia.org/wiki/LogSumExp).
- The paper of this phase, Robert Tibshirani, *Regression Shrinkage and Selection via the Lasso* (Journal of the Royal Statistical Society, Series B, 1996): the price on large weights that 'Regularization: L1 and L2' adds; scikit-learn's default alpha=1.0 is that price.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Only step 3 reads the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/077-many-classes-softmax/`](../../gym/077-many-classes-softmax/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/linear/softmax.py`](../../src/scratch/linear/softmax.py) (`src/scratch/` is the project's library of ideas built by hand).

### 1. Fill the three gaps (5 min)

Open [`gym/077-many-classes-softmax/task.py`](../../gym/077-many-classes-softmax/task.py). Its top explains every word. **Softmax** turns a row of scores into probabilities, the **cross-entropy** says how wrong the scores are, the **gradient** is its list of slopes, one per weight. `one_hot()` and the training loop are given. Three places are marked `# YOUR CODE`:

1. **`softmax(z)`**: theory part 3, the safe version: subtract each row's maximum (`keepdims=True`), `np.exp`, divide by each row's sum. Two or three lines.
2. **`cross_entropy(z, labels)`**: theory parts 4 and 5: log-sum-exp of each row, minus the score of the right class, averaged. Two or three lines.
3. **`cross_entropy_gradient(xb, labels, w)`**: theory part 6, Xᵀ (P − Y) ÷ n. Two lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/077-many-classes-softmax
```

Before you write anything: `10 failed`. The tests check softmax on the page's values and against **SciPy's** `softmax` for scores up to ±1,000, failing on any overflow warning; the cross-entropy on the page's 0.4170 and 2.3170, against SciPy, and on the sure, wrong row (0, −800), which must cost 800 without a warning; the gradient on the page's one-product example and against the gradient measured by nudging (`gradient_check()` of 'Slopes: the derivative'); and the given `fit()`, which uses your gradient, on the four orders (the probabilities of the sigmoid model) and against **scikit-learn's** `LogisticRegression(alpha=0)` with three classes, to four decimal places. When you see `10 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run it (1 min)

```bash
uv run python gym/077-many-classes-softmax/task.py
```

It needs no database. What it printed on our server with the solution, in about 2 seconds (one long line is cut at the end):

```
softmax(2, 1, 0.1)       [0.659, 0.2424, 0.0986]  (page: [0.659, 0.2424, 0.0986])
softmax(1000, 1001, 1002) [0.09, 0.2447, 0.6652]  (page: [0.09, 0.2447, 0.6652])
cross-entropy, right class 0: 0.4170  (page: 0.4170)
cross-entropy of (0, -800), right class 1: 800.0  (page: 800.0)
gradient of one row at W = 0: [[-0.667, 0.333, 0.333], [-1.333, 0.667, 0.667]]
four orders, 2 classes: 10 steps, probabilities of late [0.2039, 0.3884, 0.6116, 0.7961]  (page: ...)
three made-up classes: 3151 steps, training accuracy 96.00%
```

Python counts from 0, so "class 0" in the code is the first class of the page. Your three functions turn scores of 1,000 into the right probabilities, charge 800 for a sure mistake, and train the four orders into the same model as the sigmoid of 'Logistic regression by hand'.

### 3. The full measurement (3 min)

[`ten_categories.py`](../../labs/077-many-classes-softmax/ten_categories.py) uses the finished code of `src/scratch/linear/` and `src/scratch/numbers/`, so it works before you fill your gaps. Open it while it runs: its top lists the parts and explains every word. About 2 minutes, most of it the training runs of part 4:

```bash
uv run python labs/077-many-classes-softmax/ten_categories.py
```

What it printed on our server in one run (some lines are shortened, and part 6's per-category list is cut):

```
0. The worked example: scores (2, 1, 0.1) for three classes, the right class is 0
   softmax [0.659, 0.2424, 0.0986] (adds up to 1.0000)
   cross-entropy: logsumexp 2.4170 − 2 = 0.4170 = −ln(0.6590); if the right class were 2: 2.3170
   gradient P − Y [-0.341, 0.2424, 0.0986]; nudging agrees: relative error 3.3e-11 (ok: True)
   the long way, through the table of slopes of softmax: [-0.341, 0.2424, 0.0986]
   two classes: softmax(0.5, 2.0) = [0.1824, 0.8176]
   sigmoid(2.0 − 0.5) = sigmoid(1.5) = 0.8176
   four orders, softmax (2 classes): 10 steps, biases [1.1352, -1.1352], weights [-0.9082, 0.9082]
      class 1 minus class 0: bias -2.2705, weight 1.8164; logistic regression: bias -2.2705, weight 1.8164

1. Breaking the naive softmax, and the repair
   (1000, 1001, 1002) float64      naive [nan, nan, nan]  safe [0.09, 0.2447, 0.6652]
   (-1000, -1001, -1002) float64   naive [nan, nan, nan]  safe [0.6652, 0.2447, 0.09]
   (100, 101, 102) float64         naive [0.09, 0.2447, 0.6652]  safe [0.09, 0.2447, 0.6652]
   (100, 101, 102) float32         naive [nan, nan, nan]  safe [0.09, 0.2447, 0.6652]
   e^z overflows above z = ln(largest number): float64 709.78, float32 88.72
   e^z underflows to 0 below about: float64 -744.44, float32 -103.28
   scores spread by    float32    float64     safe softmax, both
                10      0.00%      0.00%     no inf, no nan
                30      1.64%      0.00%     no inf, no nan
               100     87.11%      0.00%     no inf, no nan
               300     99.23%      8.56%     no inf, no nan
   scores (0, -800): softmax [1.0, 0.0]
      ln(softmax) [0.0, -inf], log_softmax [0.0, -800.0]
      cross-entropy if the right class is 1: naive −ln(p) inf, from the scores 800.0
   time for 100,000 rows of 10 (median of 7): naive 11.72 ms, safe 18.12 ms

2. The data: ten categories, seven numbers, split by the first day of sale
   20,745 products (0 dropped for a missing number); training 16,962 (first sold before 2018-06-01), test 3,783
   baseline: always 'bed_bath_table', accuracy on the test 14.54%

3. The gradient Xᵀ (P − Y) ÷ n on the training products (standardized log inputs)
   at W = 0     : cross-entropy 2.3026, nudging: relative error 4.7e-10 (ok: True)
   at W = random: cross-entropy 3.0652, nudging: relative error 3.0e-10 (ok: True)
   one gradient (16,962 rows, 8 columns, 10 classes): 5.62 ms (median of 20)

4. Learning rates (at most 2,000 steps each, tolerance 1e-6)
   steepest 2.4049, flattest 0.2947; safe at the start (every p = 1/10): 2 × 10 / steepest = 8.32; ...
   η = 2.0  1,318 steps, stopped: gradient  training cross-entropy 1.877086, test accuracy 29.76%
   η = 4.0    656 steps, stopped: gradient  training cross-entropy 1.877086, test accuracy 29.76%
   η = 8.0  2,000 steps, stopped: max_steps training cross-entropy 2.018238, test accuracy 24.27%
   without the logarithm, η = 4: 2,000 steps, stopped: max_steps, training cross-entropy 1.889916, ...

5. Ours (η = 4) against scikit-learn's LogisticRegression(alpha=0), 10 classes
   rows of W add up to 0: ours 9.3e-15, scikit-learn 2.4e-15
   largest difference of the scaled weights: 2.6e-04
   largest difference of the test probabilities: 5.3e-05
   ours          accuracy 29.76%, test cross-entropy 1.9454
   scikit-learn  accuracy 29.76%, test cross-entropy 1.9454
   same category picked for 100.00% of the 3,783 test products (0 differ)
   time to train: ours 7.92 s (656 steps), scikit-learn 498 ms (63 rounds, median of 5)

6. What it mixes up: the most common mistakes on the test
          truth       predicted  products
  health_beauty  sports_leisure       145
     housewares  bed_bath_table       140
     housewares  sports_leisure       132
   ...

7. The same model on a random split (80% training, seed 77), for comparison
   training 16,596, test 4,149: accuracy 30.85%, baseline 14.20%
```

What to look at:

- **Part 1:** nan at 1,000 in float64 and at 100 in float32; 87% of rows broken in float32 at a spread of 100; the safe version never breaks; −800 instead of −inf.
- **Parts 0 and 3:** the gradient P − Y agrees with nudging to about 1e-10, on one row and on 16,962 products.
- **Part 4:** η = 8 never settles, although it is below the start limit of 8.32.
- **Part 5:** the same category for every test product as scikit-learn, and about 12 times slower.
- **Parts 6 and 7:** what the model confuses, and why 29.76% is honest but weak.

We ran the script three times; every number except the times was the same in each run, and the theory gives the medians of the times (5.75 s, 495 ms, 4.50 ms, 12.70 and 19.13 ms; this run printed 7.92 s, 498 ms, 5.62 ms, 11.72 and 18.12 ms). Try `SoftmaxRegression(learning_rate=1.5)` on the shop (below the always-safe 1.66) and count the steps.

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_linear_softmax.py
```

[`tests/test_scratch_linear_softmax.py`](../../tests/test_scratch_linear_softmax.py) compares `softmax()`, `logsumexp()` and `log_softmax()` with **SciPy's** functions to 12 digits on scores up to ±1,000 (and float32) without a warning, and checks that the naive softmax really breaks; `cross_entropy()` and its gradient with **PyTorch's** `cross_entropy` and its automatic gradients, on the processor in float64, to 12 digits; the gradient of the weights with nudging, and a classic wrong gradient (without the one-hot rows) that the check must reject; that two classes give the sigmoid and the log loss of 'Logistic regression by hand'; and `SoftmaxRegression` against **scikit-learn's** `LogisticRegression(alpha=0)` with three classes on made-up data with inputs of very different sizes: biases and weights to 4 decimal places, probabilities to 5, predicted classes exactly. On ours: `22 passed` in about 8 seconds, most of it loading PyTorch.

The module, [`src/scratch/linear/softmax.py`](../../src/scratch/linear/softmax.py), reuses `Standardizer` and `NotConvergedWarning` of 'Linear regression by gradient descent' and `gradient_descent()` of 'Gradient descent by hand': only softmax, log-sum-exp, the cross-entropy and its gradient are new. Use it like this:

```python
from scratch.linear.softmax import SoftmaxRegression, cross_entropy, softmax

model = SoftmaxRegression(learning_rate=4.0).fit(x_train, categories)  # any labels
p = model.predict_proba(x_test)  # (n, K): column k belongs to model.classes_[k]
guess = model.predict(x_test)  # the category with the highest probability
print(model.classes_, model.bias, model.weights.shape, model.steps, model.converged)
```

### What you built

- The safe softmax, the cross-entropy from the scores and its gradient, written by you: [`gym/077-many-classes-softmax/task.py`](../../gym/077-many-classes-softmax/task.py)
- The finished module in the library of ideas built by hand: `softmax_naive()` (to be broken), `softmax()`, `logsumexp()`, `log_softmax()`, `one_hot()`, `cross_entropy()`, `cross_entropy_gradient_scores()`, `cross_entropy_gradient()` and the class `SoftmaxRegression` with `fit()`, `decision_function()`, `predict_proba()` and `predict()`: [`src/scratch/linear/softmax.py`](../../src/scratch/linear/softmax.py), with tests against SciPy, PyTorch and scikit-learn in [`tests/test_scratch_linear_softmax.py`](../../tests/test_scratch_linear_softmax.py)
- A lab that breaks the naive softmax and measures how often, trains the model on the shop's ten categories and compares it with scikit-learn: [`labs/077-many-classes-softmax/ten_categories.py`](../../labs/077-many-classes-softmax/ten_categories.py), with every number in [`results.md`](../../labs/077-many-classes-softmax/results.md)
- An answer for Priya: from weight, size, photos and listing lengths alone, the model picks the right one of ten categories for 29.76% of new products, twice the 14.54% of always guessing `bed_bath_table`, and it mostly confuses household goods with sports, furniture and bed-and-bath products. The plain numbers are not enough; the words and photos are where the category lives.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **score** (logit) is one number per class; **softmax** turns K scores into K probabilities that add up to 1; the **cross-entropy** is the average of −ln(probability of the right class); a **one-hot vector** is a row of zeros with a 1 at the right class; **float32** and **float64** are decimal numbers of 4 and 8 bytes; **nan** means "not a number".

**1.** The scores (2, 1, 0.1) give e^z = 7.389, 2.718 and 1.105, which add up to 11.21. What probability does softmax give the first class?

- A. 0.242
- B. 0.333
- C. 0.5
- D. 0.659

**Your answer:**

**2.** The safe softmax subtracts each row's largest score before e^. Why does that not change the probabilities?

- A. It does change them a little, but the change is smaller than float64's rounding
- B. The largest score is always 0 anyway after standardizing
- C. Subtracting turns the scores into probabilities directly, so e^ is no longer needed
- D. e^(z − m) = e^z × e^(−m), and the factor e^(−m) is in the top and in every term of the bottom, so it cancels

**Your answer:**

**3.** The naive softmax of (100, 101, 102) was right in float64 and gave nan, nan, nan in float32. Why?

- A. float32 cannot hold numbers above 100
- B. float32 rounds 100, 101 and 102 to the same number
- C. e^z overflows to inf above z = 88.72 in float32 (709.78 in float64), and inf ÷ inf is nan
- D. NumPy's exp is not defined for float32

**Your answer:**

**4.** With the scores (2, 1, 0.1), log-sum-exp is 2.4170. What is the cross-entropy if the right class is the third (score 0.1)?

- A. 0.099
- B. 0.417
- C. 2.317
- D. 2.417

**Your answer:**

**5.** For one example with the probabilities (0.659, 0.242, 0.099) and the first class right, what is the gradient of the cross-entropy along the three scores?

- A. (0.659, 0.242, 0.099)
- B. (0.341, −0.242, −0.099)
- C. (−1, 0, 0)
- D. (−0.341, 0.242, 0.099)

**Your answer:**

**6.** Trained with two classes on the four orders, our softmax regression gave the weights −0.9082 and 0.9082 per thousand km, and the same probabilities as the logistic regression with weight 1.8164. Why?

- A. With two classes, softmax depends only on the difference of the two scores: p₂ = σ(z₂ − z₁), and 0.9082 − (−0.9082) = 1.8164
- B. The softmax model is wrong by a factor of 2 and needs twice as many steps
- C. Softmax rounds every weight to half its value
- D. The two models only agree on these four orders by chance

**Your answer:**

**7.** For the scores (0, −800), `np.log(softmax(z))` gave [0, −inf], and `log_softmax(z)` gave [0, −800]. Why the difference?

- A. The probability e^(−800) ÷ (1 + e^(−800)) underflows to exactly 0, and ln(0) is −inf; log-softmax computes z − logsumexp(z) without ever forming that probability
- B. log_softmax uses float32, which holds smaller numbers than float64
- C. np.log has a bug for numbers near 0
- D. log_softmax clips the probability at 2.2e-16 before taking the log

**Your answer:**

**8.** On the shop, our model picked the right one of ten categories for 29.76% of the test products; always guessing `bed_bath_table` gave 14.54%. What is the honest reading?

- A. The model is useless, because it is wrong most of the time
- B. It is about twice the baseline, but weak: weight, size, photos and listing lengths say little about what a product is; the page is about the mechanics
- C. 29.76% is excellent for ten classes, so the shop can switch the sellers' choice off
- D. The baseline is wrong, because a random guess would give 50%

**Your answer:**

**9.** On the shop, the learning rate 8 never settled, although the limit at the start (every probability 1/10) was 8.32. Why?

- A. The gradient formula stops being right for rates above 4
- B. The walk reached the bottom, but the tolerance was too strict to notice
- C. As the probabilities move away from 1/10, the loss bends more (up to 1/2 per unit instead of 1/10), so the start limit no longer holds; 4 ÷ steepest = 1.66 is safe everywhere
- D. The standardizer learned other averages for that rate

**Your answer:**

**10.** Adding the same number to the weights of every class for one input changes no probability, so many weight tables are equally good. Why did ours and scikit-learn's still agree number by number?

- A. scikit-learn rounds its weights to make them match other libraries
- B. Both start at W = 0, and every step keeps the K weights of each input adding up to 0 (each row of P − Y adds up to 0), so both land on the one solution whose rows add up to 0
- C. With ten classes the solution is unique, unlike with two
- D. They did not agree: only the probabilities matched

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Softmax:** turns a list of K scores (logits) into K probabilities that add up to 1: e^(z_k) ÷ Σ e^(z_j).
- **Cross-entropy:** the average of −ln of the probability the model gave to the right class.
- **Numerically stable:** computed so that overflow (numbers too large, becoming infinity) and underflow (too small, becoming 0) cannot turn the answer into infinity or "not a number".
- **Log-sum-exp:** ln Σ e^(z_j), computed safely by first subtracting the largest score.

### Machine learning engineering

**1. Implement a numerically stable softmax.**

*Where the naive version breaks, the trick, why it is exact, and the axis.*

**2. What is log-sum-exp, and why compute the cross-entropy from logits?**

*The logarithm of a probability that is too small to store.*

**3. Derive the gradient of the softmax cross-entropy with respect to the logits.**

*Two lines from log-sum-exp; what it means; what it becomes for the weights.*

**4. How is softmax regression related to logistic regression?**

*Two classes, the difference of the scores, and the weights that are not unique.*

**5. Why does PyTorch's `cross_entropy` take logits and not probabilities?**

*Stability, and the bug of applying softmax twice.*

**6. Implement layer normalization.**

*Mean and variance of each example's own vector, ε, γ and β.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers two, which ask for the same thing in two banks:

| Question | In our words | Where the answer is |
|---|---|---|
| AI 108 · ML 79 | Implement a numerically stable softmax and log-sum-exp; AI 108 adds layer normalization | Theory parts 3 and 4 (the max trick, log-sum-exp), part 10 (layer norm), practice step 1, and the model answers of interview questions 1, 2 and 6 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 077 | [Many classes: softmax](phase-07-linear-models/077-many-classes-softmax.md) | Scratch | 7/10 | 9/10 | 2027-03-12 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 077 · Many classes: softmax | Product category (10 most common) from 7 numbers per product (weight, sizes, photos, name and description lengths; ln(1 + x), standardized), softmax regression by hand (scratch.linear.softmax, η = 4), 16,962 products first sold before June 2018, test 3,783 after | test accuracy 29.76% (test cross-entropy 1.9454); the same category as scikit-learn for all 3,783 test products; 656 steps, 5.75 s | baseline (always bed_bath_table): 14.54%; scikit-learn LogisticRegression(alpha=0): 29.76%, 495 ms | `uv run python labs/077-many-classes-softmax/ten_categories.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 077: many classes, softmax"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Logistic regression by hand', theory part 2: |z| is never negative, so e^(−|z|) is between 0 and 1 for any z: e^(−1000) is 0, e^0 is 1, never inf. The two forms then rebuild the sigmoid on either side of 0. This page's max trick is the same idea for many scores: shift them so that the largest is 0, and every e^ is at most 1.
*Why not the others:* A: speed is not the point; both powers cost the same. B: the sigmoid is never negative; both forms give a number between 0 and 1. C: no rounding happens; it is about overflow.

**2. B.** Taught in 'Logistic regression by hand', theory part 5: the gradient of the squared error changes by 2 × x² per unit of a weight, the log loss's by p (1 − p) × x², and p (1 − p) is at most 0.25, an eighth of 2. Less bend allows longer steps: 8 ÷ steepest instead of 1 ÷ steepest. This page finds the same kind of limit for softmax: the bend is at most 1/2 per unit, which gives 4 ÷ steepest.
*Why not the others:* A: the size of a number in memory has nothing to do with the step. C: the limit holds for any data. D: scikit-learn's solver is a different method; the 8 comes from the loss.

**3. C.** Taught in 'Logistic regression by hand', theory part 2: the sigmoid is symmetric around 0.5, so σ(2) + σ(−2) = 1 and σ(−2) = 1 − 0.881 = 0.119. This page shows that softmax with two classes is the sigmoid of the difference of their scores, so the same symmetry holds: swap the two scores and the two probabilities swap.
*Why not the others:* A: a probability is never negative. B: σ is never exactly 0 for a finite score. D: 0.5 is σ(0).

**4. A.** Taught in 'Linear regression by gradient descent', theory part 4: the largest stable rate is 1 ÷ steepest = 1 ÷ 2.5 = 0.4; above it, one step multiplies the distance to the bottom by more than 1 in size, and the walk flies away. This page computes the same steepness for the shop's inputs, 2.4049, and derives the limits of the cross-entropy from it.
*Why not the others:* B: 1.0 ignores the steepness. C: 2.5 is the steepness itself, not its inverse. D: 6.25 is 2.5 squared.

**5. D.** Taught in 'Linear regression by gradient descent', theory part 6: b = b′ − weight × average = 11 − (−2.5 × 2) = 11 + 5 = 16. Minus a negative number adds. This page's `SoftmaxRegression` turns the weights of each class back into the original units with the same formula, once per class.
*Why not the others:* A: 6 is what a weight of +2.5 would give. B: 8.5 subtracts the weight once, without the average. C: 11 is the scaled bias, unchanged.

**6. B.** Taught in 'Batches, noise and bumpy ground', theory part 6: a convex loss has one valley; any walk downhill ends at the same lowest level, whatever the start. The cross-entropy of softmax regression is convex, like the log loss and the squared error of a line, so gradient descent cannot get stuck.
*Why not the others:* A: a convex loss can take any size. C: that is a loss with many dips, the opposite. D: a constant gradient belongs to a straight line, not a valley.

**7. B.** Taught in 'Slopes: the derivative', theory part 5: along x, with y held at 3, f = 3x has slope 3; along y, with x held at 2, f = 2y has slope 2. So the gradient is (y, x) = (3, 2). This page's gradient of the cross-entropy is a list of partial derivatives too, one per score and one per weight.
*Why not the others:* A: that is the point itself. C: 6 is the value x × y at the point. D: 5 is x + y.

**8. C.** Taught in 'Matrices: tables that transform', theory part 5: (n × m) times (m × p) gives (n × p), and the inner sizes (8 and 8) must match: 16,962 rows of 10 numbers. This is exactly this page's table of scores: one row per product, one score per category.
*Why not the others:* A: (8, 10) is W itself. B: (16962, 8) is X itself. D: only the inner sizes must match; the outer ones can differ.

**9. C.** Taught in 'Broadcasting: math without loops', theory part 5: shapes line up from the right; (4,) becomes (1, 4), and the size 1 is reused for each of the 32,949 rows. A mean over axis 1 would have shape (32949,), which does not line up, and needs `keepdims=True`. This page's safe softmax subtracts each row's maximum, so it needs `max(axis=1, keepdims=True)`.
*Why not the others:* A: NumPy adds nothing by itself. B: axis 0 gives one mean per column, four numbers. D: axis 0 goes down the rows, so the means are per column.

**10. A.** Taught in 'NULL: the value that is not there', theory part 5: a join keeps a pair when its condition is true; for a NULL key it is unknown, so the 610 products without a category drop out, and so do the 13 whose category has no English name. This page's query joins `products` to `category_translation` the same way: its ten categories all have English names, so it loses none of their products.
*Why not the others:* B: a join is exact, never random. C: the join does not look at orders. D: the products have one row each; a join can only multiply rows, never merge them.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** p₁ = 7.389 ÷ 11.21 = 0.659. The largest score gets the largest share, and each score 1 higher means e ≈ 2.718 times the probability: 0.659 ÷ 0.242 = 2.72.
*Why not the others:* A: 0.242 is the second class. B: 0.333 is one third, what three equal scores would give. C: 0.5 has no meaning with three classes here.

**2. D.** Adding (or subtracting) the same number to every score multiplies every e^ by the same factor, which cancels in the division. (1000, 1001, 1002) and (0, 1, 2) give the same 0.0900, 0.2447, 0.6652. After the shift, every e^ is at most 1 and the bottom is at least 1: no overflow, no 0 ÷ 0.
*Why not the others:* A: the change is exactly zero, not small. B: standardizing acts on the inputs, not on the scores, and the largest score is rarely 0. C: e^ is still needed; the shift only moves the scores.

**3. C.** The largest float32 is about 3.4 × 10³⁸, and e^88.72 reaches it; e^100 is about 2.7 × 10⁴³, so it becomes inf, every term does, and inf ÷ inf is nan. float64 goes up to e^709.78, so (100, 101, 102) is fine there and (1000, 1001, 1002) is not.
*Why not the others:* A: float32 holds numbers up to 3.4 × 10³⁸; it is e^100 that is too big, not 100. B: float32 keeps about 7 digits, plenty for 100, 101, 102. D: exp works in float32; it overflows there sooner.

**4. C.** The loss is logsumexp(z) − z_right = 2.4170 − 0.1 = 2.3170, which is −ln(0.0986): the model gave the right class under 10%, and pays for it. With the first class right, it would be 0.4170.
*Why not the others:* A: 0.099 is the probability, not its loss. B: 0.417 is the loss if the first class is right. D: 2.417 is log-sum-exp itself, without subtracting the right score.

**5. D.** The slope along each score is p − y: (0.659 − 1, 0.242 − 0, 0.099 − 0) = (−0.341, 0.242, 0.099). The step goes against it: it raises the right class's score and lowers the others, each by its own probability. The three numbers add up to 0.
*Why not the others:* A: that is p, without subtracting the one-hot row; the test of this page shows that the gradient check rejects it. B: the sign is flipped: that slope points downhill, and the step would climb. C: that is −y only, without p.

**6. A.** p₂ = e^(z₂) ÷ (e^(z₁) + e^(z₂)) = σ(z₂ − z₁). Only the difference of the two scores counts: biases 1.1352 and −1.1352 give −2.2705, weights −0.9082 and 0.9082 give 1.8164, the logistic model of 'Logistic regression by hand'. The walk splits the difference into halves of opposite sign because it keeps the weights of each input adding up to 0.
*Why not the others:* B: the model is not wrong; both took 10 steps at η = 4. C: no rounding happens; the halves come from the sum-zero walk. D: the equality holds for any data: two-class softmax is the sigmoid.

**7. A.** e^(−800) is about 4 × 10⁻³⁴⁸, below float64's smallest number (about 5 × 10⁻³²⁴), so the probability is exactly 0 and its log is −inf. log-softmax is z − logsumexp(z) = −800 − 0 = −800, computed from the scores. The same reason makes the cross-entropy from the scores give 800 where −ln(p) gives inf.
*Why not the others:* B: float32 holds smaller numbers, not larger ones: it underflows sooner. C: np.log(0) = −inf is correct; the 0 was the problem. D: no clip is used; that was the log loss of 'Logistic regression by hand'.

**8. B.** 1,126 of 3,783 right against 550 for the baseline: about twice, but wrong seven times in ten. The confusion table shows where: household goods were taken for bed-and-bath, sports and furniture products, which can have the same size and weight. The mechanics (softmax, cross-entropy, gradient, the walk) are the point, and they agree with scikit-learn product by product.
*Why not the others:* A: twice the baseline is a real signal, even if too weak to use alone. C: wrong seven times in ten is far from good enough to replace the sellers' choice. D: a random guess among ten classes is right about 10% of the time, not 50%.

**9. C.** The bend of the cross-entropy along one example's scores is the table diag(p) − p pᵀ, whose largest stretch is 1/K when all probabilities are equal and up to 1/2 when they are not. At the start η = 8 is safe; once the walk makes some categories likely, the bowl steepens and the steps overshoot for ever (training cross-entropy 2.018 instead of 1.877). 4 ÷ 2.4049 = 1.66 is safe everywhere; 4 still worked.
*Why not the others:* A: the gradient passed the check to 1e-10; the rate is the problem. B: the walk never reached flat ground; its loss stayed above the bottom. D: the standardizer does not depend on the learning rate.

**10. B.** Each row of P − Y adds up to 1 − 1 = 0, so each row of the gradient Xᵀ (P − Y) ÷ n adds up to 0 over the classes, and a walk from W = 0 keeps every row of W at a sum of 0. scikit-learn's solver also starts at 0 and moves along combinations of gradients, so it lands on the same table: its rows added up to 0 within 2.4e-15, and the scaled weights differed by at most 2.6e-4.
*Why not the others:* A: scikit-learn does no such rounding. C: the extra freedom exists for any number of classes. D: the weights agreed to 2.6e-4 as well as the probabilities to 5.3e-5.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Implement a numerically stable softmax.

```python
import numpy as np


def softmax(z, axis=-1):
    z = np.asarray(z, dtype=np.float64)
    shifted = z - z.max(axis=axis, keepdims=True)  # largest becomes 0
    e = np.exp(shifted)  # every value in (0, 1]: no overflow
    return e / e.sum(axis=axis, keepdims=True)  # denominator >= 1: no 0 / 0
```

- **Why naive breaks:** exp overflows above about 709.78 in float64 and 88.72 in float32 (measured: nan for scores of 1,000 in float64, of 100 in float32; 87% of rows broken in float32 when the scores spread by 100), and underflows below about −744, giving 0 ÷ 0.
- **Why the trick is exact:** softmax is **shift-invariant**: softmax(z − c) = softmax(z), because e^(−c) cancels in the ratio. With c = max(z), exp's arguments are ≤ 0 and the denominator is ≥ 1.
- **Details:** take the max **per row** (`axis`, `keepdims=True`), not of the whole batch; masked positions at −inf work as long as one entry per row is finite; it costs one extra pass (12.70 vs 19.13 ms for 100,000 × 10 here). Test against `scipy.special.softmax` and with scores of ±1,000.

#### 2. What is log-sum-exp, and why compute the cross-entropy from logits?

- **LSE:** logsumexp(z) = log Σ e^(z_j) = m + log Σ e^(z_j − m), m = max(z); no overflow, and the log's argument is ≥ 1. Example: logsumexp(1000, 1001, 1002) = 1002.4076.
- **Log-softmax:** log p_k = z_k − logsumexp(z). For z = (0, −800), log(softmax(z)) gives −inf (the probability underflows to 0), log-softmax gives −800.
- **Cross-entropy from logits:** CE = logsumexp(z) − z_y. No probabilities, no clipping, and the loss of a confidently wrong example stays finite and correct (800, not inf). The same trick in the binary case is softplus: log(1 + e^z) − y z (`BCEWithLogitsLoss`).
- LSE is also a smooth maximum: max(z) ≤ LSE(z) ≤ max(z) + log K.

#### 3. Derive the gradient of the softmax cross-entropy with respect to the logits.

- **Write the loss as** L = logsumexp(z) − z_y.
- **Differentiate:** ∂ logsumexp / ∂z_k = e^(z_k) ÷ Σ e^(z_j) = p_k; ∂z_y / ∂z_k = 1 if k = y else 0. So **∂L/∂z = p − y_onehot**.
- **Long way:** softmax Jacobian ∂p_i/∂z_j = p_i (δ_ij − p_j), times ∂L/∂p = −y ÷ p; the 1 ÷ p_y cancels and gives the same p − y.
- **Example:** z = (2, 1, 0.1), y = class 0: p = (0.659, 0.242, 0.099), gradient (−0.341, 0.242, 0.099); the entries sum to 0. A finite-difference check agreed to 3.3e-11.
- **For the weights** of a linear model Z = XW: **∇_W L = Xᵀ (P − Y) ÷ n**, shape (d + 1) × K. Convex in W; the per-example Hessian along the logits, diag(p) − ppᵀ, has eigenvalues ≤ 1/2, so η < 4 ÷ λ_max(XᵀX ÷ n) is always safe.

#### 4. How is softmax regression related to logistic regression?

- **Two classes:** p₂ = e^(z₂) ÷ (e^(z₁) + e^(z₂)) = σ(z₂ − z₁). Softmax regression with K = 2 is logistic regression on the difference of the two score vectors, and the cross-entropy is the log loss.
- **Over-parametrized:** adding the same vector to every class's weights changes no probability, so without a penalty the minimizer is not unique. Fixes: fix one class at 0 (the K − 1 "reference class" form, what logistic regression does), add L2 regularization, or start at 0: gradient descent keeps each row of W summing to 0 (each row of P − Y sums to 0), and lands on the sum-zero solution, as scikit-learn's lbfgs did (rows summed to 0 within 1e-14).
- **Measured:** the four orders trained with two classes gave weights ±0.9082 and biases ±1.1352, whose differences are exactly the logistic model's 1.8164 and −2.2705.
- **scikit-learn 1.10:** `LogisticRegression` uses the multinomial loss for ≥ 3 classes; the default alpha=1.0 is L2-regularized, so compare with `alpha=0`. On the shop's ten categories it picked the same class as ours for all 3,783 test products.

#### 5. Why does PyTorch's `cross_entropy` take logits and not probabilities?

- **Stability:** it computes log-softmax internally with the LSE trick; from probabilities it would have to take log(p), and p may have underflowed to 0 (−inf) or been rounded.
- **Efficiency and gradient:** fused log-softmax + negative log-likelihood has the simple, exact gradient softmax(z) − y.
- **The bug:** applying `softmax` in the model and then `cross_entropy` applies softmax twice. Probabilities in [0, 1] become much flatter (e^1 is only 2.7 times e^0), the gradients shrink, and training is slow and wrong without any error. Output raw logits; apply softmax only at prediction time when probabilities are needed. (`nn.NLLLoss` is the variant that expects log-probabilities.)

#### 6. Implement layer normalization.

```python
def layer_norm(x, gamma, beta, eps=1e-5):
    mean = x.mean(axis=-1, keepdims=True)  # per example, over its features
    var = x.var(axis=-1, keepdims=True)  # population variance (divide by d)
    return gamma * (x - mean) / np.sqrt(var + eps) + beta
```

- **What:** normalizes each example over its own features (the last axis), then a learned per-feature scale γ and shift β (initialized to 1 and 0). Unlike batch norm it does not depend on the batch, so training and inference behave the same and batch size 1 works: why transformers use it (and RMSNorm, which drops the mean).
- **Stability:** ε keeps a constant row (variance 0) from dividing by zero; compute the statistics in float32 even under fp16; this is the per-row cousin of standardizing columns.
- **Example:** (2, 4, 6, 8): mean 5, variance 5, output (−1.342, −0.447, 0.447, 1.342) with γ = 1, β = 0. The backward pass and batch norm are in 'Normalization by hand'.

### Answers: practice

The three gaps of `gym/077-many-classes-softmax/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `softmax()`, replace `return np.full(z.shape, 1.0 / z.shape[1])` with:

```python
e = np.exp(z - z.max(axis=1, keepdims=True))  # the largest becomes e^0 = 1
return e / e.sum(axis=1, keepdims=True)
```

`z.max(axis=1, keepdims=True)` has shape (n, 1): one maximum per row, as a column, which broadcasting subtracts from each row's K scores. After the shift every e^ is between 0 and 1.

**Gap 2**, in `cross_entropy()`, replace `return float(np.log(z.shape[1])) + 0.0 * float(right.sum())` with:

```python
m = z.max(axis=1, keepdims=True)  # the largest score of each row, as a column
log_sum_exp = m + np.log(np.sum(np.exp(z - m), axis=1, keepdims=True))
return float(np.mean(log_sum_exp.ravel() - right))
```

`log_sum_exp` has shape (n, 1) and `right` shape (n,): without `.ravel()` (which turns the column into a plain list) the subtraction would broadcast to an (n, n) table, the silent trap of 'Broadcasting: math without loops'. For (2, 1, 0.1) with the first class right: 2.4170 − 2 = 0.4170.

**Gap 3**, in `cross_entropy_gradient()`, replace `return np.zeros_like(w)` with:

```python
p = softmax(xb @ w)  # (n, K): the probabilities of every class
return xb.T @ (p - one_hot(labels, w.shape[1])) / len(labels)
```

For the one product x = (1, 2) at W = 0 with the first class right: P − Y = (−2/3, 1/3, 1/3), and Xᵀ (P − Y) = [[−0.667, 0.333, 0.333], [−1.333, 0.667, 0.667]].

---

<!-- nav:start -->
**Previous:** [076 · Likelihood and priors](076-likelihood-and-priors.md) · **Next:** [078 · Drill: two pointers on text](078-drill-two-pointers-on-text.md) · [Phase 07: Lines and curves: linear models by hand](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 15 iterations)
<!-- nav:end -->
