# 056 · Randomness you can repeat

`ML` · `Scratch` · [Phase 05: Numbers, vectors and gradients](README.md) · 30 minutes

**Goal:** control the random numbers that training uses, so that any result can be produced again, and measure on the late-delivery model how much a score moves when nothing changes but the random seed. Write by hand the three numbers that describe such a list of scores (the mean, the variance and the standard deviation) and a toy random number generator that shows what a seed really is.

**You will learn:** where randomness hides in training (starting values, the order of the examples, splits and samples); how a computer makes "random" numbers from a formula, and why the same seed gives the same numbers; the mean, the variance and the standard deviation, each formula read out loud and worked through with small numbers; why the variance of a sample divides by n − 1 and not by n, measured with dice; how to seed Python, NumPy, scikit-learn and PyTorch, and why NumPy's `default_rng` beats the old global `np.random.seed`; what still is not repeatable, above all on a graphics card, as PyTorch's documentation says today; and how far one model's score moved over 30 seeds on our server (from 63 to 168 late orders caught, in the worst case).

**Words you need first:**

- **Model, training, test set:** a model is a rule that makes a prediction; training lets a program find the rule from examples; the test set is the examples kept aside as the exam ('Look before you model'). The **late-delivery model** predicts which orders of Orbit's shop will arrive late ('The first model, end to end').
- **Split by time:** the orders bought before 1 June 2018 train the model, the orders bought from that day on are the exam: 77,867 and 18,603 orders ('Look before you model').
- **Seed:** the starting number of a random number generator; the same seed gives the same "random" numbers ('The first prediction'). Part 2 opens it up.
- **Gradient descent, mini-batch, epoch:** gradient descent improves a model by small steps downhill ('Gradient descent by hand'); a mini-batch is the handful of examples one step looks at, and an epoch is one pass over all the examples ('Batches, noise and bumpy ground').
- **NumPy:** the Python library for fast math on lists and tables of numbers.

> **From Kenji, head of the machine learning platform:** Two people on my team trained the late-delivery model last week and got different scores from the same code and the same data. One of them now says his change makes the model better, because his score went up by eight orders. I cannot tell whether that is real or luck. I need two things: runs that give the same number every time we repeat them, and a measurement of how much the score moves by chance alone, so that we know which differences to take seriously.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Write the mean, the variance and a toy generator, then measure the seeds | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: the split and the score of the late-delivery model (this iteration measures how much that score moves), the random guess of the first prediction, and a few older ideas about randomness and order (sampling in a language model, the hash of Python's text, ties in SQL). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 056` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **late-delivery model** predicts which orders of Orbit's shop will arrive late; the **test set** (the exam) is the set of orders kept aside to score it; a **seed** is the starting number of a random number generator.

**1.** *(review: 'Look before you model')* The lab split the 96,470 orders at random twice, with a test set of 18,603 orders each time: once with the seed 21, once with the seed 7. The random test set held 1,270 late orders with seed 21 and 1,253 with seed 7. Why do the two counts differ?

- A. Some orders were deleted from the database between the two runs
- B. The seed changes the size of the test set
- C. Seed 7 is a worse seed than seed 21
- D. The seed decides which orders are shuffled into the test set, so another seed picks another 18,603 orders, with a few more or fewer late ones

**Your answer:**

**2.** *(review: 'Look before you model')* You train ten versions of the late-delivery model, score each on the test set, and keep the version with the best test score. Why is the score you then report too optimistic?

- A. The test set helped choose the version, so its score includes the luck of that choice; choosing needs a separate part of the data (a validation set)
- B. Ten versions overload the database, which slows the scoring down
- C. The test set is too small to compute a score at all
- D. The best version memorized the test set while it was training

**Your answer:**

**3.** *(review: 'The first model, end to end')* Leo's team could call 10% of the exam orders (1,860 of the 18,603). The exam holds 672 late orders. How many late orders would a random pick of 1,860 exam orders hold, on average?

- A. 6.7
- B. 33.6
- C. 37.2
- D. 67.2

**Your answer:**

**4.** *(review: 'The first model, end to end')* Inside the first model's pipeline, the scaling step (`StandardScaler`) turned the distance of a made-up order from São Paulo to Recife into 2.57. What does 2.57 mean?

- A. The distance is 2.57 times the average distance
- B. The order is late with a probability of 2.57%
- C. The distance is 2.57 spreads (standard deviations) above the average distance of the training orders
- D. The order is the 2.57th longest trip of the shop

**Your answer:**

**5.** *(review: 'The first prediction')* A random guess said "late" for 6.77% of the orders, picked at random with a seed. It scored 87.34% accuracy, while the formula p × p + (1 − p) × (1 − p) expects 87.38%. Why the difference?

- A. The formula gives the average over many random guesses; one run of random guesses lands a little above or below it
- B. The formula is wrong for this shop
- C. The database rounded the dates of some orders
- D. The guess forgot to use its seed

**Your answer:**

**6.** *(review: 'How fast is your code?')* A script puts the same five words into a Python set and prints it as a list. On the same computer, two runs print the words in different orders. Why?

- A. A set sorts its words in alphabetical order, and the alphabet differs between runs
- B. Python mixes a random value, chosen at each start, into the hash of text (hash randomization), so the words land in other slots of the set in each run
- C. The words are read from the disk in a different order each time
- D. A set drops a random word and adds it back at the end

**Your answer:**

**7.** *(review: 'Tokens and generation')* With temperature 0.7 and top-p 0.9 (settings that let the model pick among the likely next tokens), three runs of the same prompt named three different databases: MySQL, Oracle and PostgreSQL. Why?

- A. The model learned something new between the runs
- B. Each next token is drawn at random according to its probability (sampling), so different draws give different texts
- C. The graphics card made a mistake in two of the three runs
- D. Temperature 0.7 changes the order of the tokens, so another token becomes the favorite each time

**Your answer:**

**8.** *(review: 'The first model, end to end')* `caught_in_top()` sorts the exam orders by their probability of being late with `np.argsort(-probabilities, kind="stable")`. Why `kind="stable"`?

- A. A stable sort is the fastest sort NumPy has
- B. It sorts from the largest number to the smallest
- C. Orders with exactly the same probability keep their original order, so the same input gives the same riskiest orders on every run
- D. It makes the probabilities add up to 1

**Your answer:**

**9.** *(review: 'How a language model works')* Before training, what are the billions of numbers inside a language model?

- A. Random numbers, which training then adjusts until the predictions are good
- B. All zeros
- C. Numbers copied from a dictionary, one per word
- D. The token IDs of the training text

**Your answer:**

**10.** *(review: 'Window functions: ranking')* Five states have exactly one seller each. "The three states with the fewest sellers", written with `ORDER BY sellers LIMIT 3`, showed three of those five. What does `FETCH FIRST 3 ROWS WITH TIES` return instead?

- A. An error, because a tie cannot be broken
- B. All five states, because it keeps every row that ties with the third one
- C. The same three states as `LIMIT 3`, always
- D. Three of the five, picked at random again on every run

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Where randomness enters training, how a computer makes it, the three numbers that describe a list of scores (each formula read out loud and worked through with small numbers first), how to control randomness in real code and where control ends, and what 30 seeds did to the late-delivery model on our server. Every new word is explained the first time it appears. All the numbers come from the commands of the practice, and are collected in [`labs/056-randomness-you-can-repeat/results.md`](../../labs/056-randomness-you-can-repeat/results.md).

### 1. Where randomness hides in training

Training uses random numbers on purpose, in at least four places:

- **Starting values.** A neural network starts as millions or billions of random numbers, which training then adjusts ('How a language model works'). Start from other random numbers, and you end somewhere a little different. ('Where to start: initialization' comes back to this.)
- **The order of the examples.** Gradient descent with mini-batches visits the examples in a shuffled order, and shuffles again for every epoch ('Batches, noise and bumpy ground'). Another order gives other steps.
- **Splits and samples.** A random split decides which examples are the exam ('Look before you model'). A random sample decides which examples the model learns from when there are too many.
- **Random parts of the model and of its use.** Some layers switch random parts off while training ('Dropout and other brakes'); a language model draws each next token at random when its temperature is above 0 ('Tokens and generation').

Think of a card game. The rules are fixed, but the shuffle decides who wins one game. Ask "who is the better player?" after one game, and luck may answer. Training is the same: one run is one shuffle. This page does two things with that fact: it makes the shuffle **repeatable** (the same seed, the same cards), and it **measures the luck** (how much the result moves from shuffle to shuffle).

The first is called **reproducibility**: running the same code on the same data again gives the same result. It is what lets a colleague check your number, lets you find a bug by running the same thing twice, and lets you rebuild a model six months later ('Which model is the real one? A registry' stores everything needed for that, the seed included).

### 2. Random numbers from a formula

A computer follows instructions; it cannot roll a die. What it can do is compute a long list of numbers that **look** random: no visible pattern, every value about equally common. A program that does this is a **random number generator**, and because its numbers come from a formula, they are called **pseudo-random** ("pseudo" means "looks like, but is not").

The oldest such formula, still in textbooks, is the **linear congruential generator** (LCG):

> xₖ₊₁ = (a × xₖ + c) mod m

Read it as "the next number is a times the current number, plus c, and then the remainder after dividing by m". The small letters under x count the steps: x₀ is the first number, x₁ the next. **mod** means "the remainder of a division": 38 mod 16 = 6, because 38 = 2 × 16 + 6. a is the **multiplier**, c the **increment**, m the **modulus**. The generator remembers one number between two calls, its **state**. The **seed** is the first state, x₀.

**A worked example** with tiny numbers: a = 5, c = 3, m = 16, seed 7.

- x₁ = (5 × 7 + 3) mod 16 = 38 mod 16 = **6**
- x₂ = (5 × 6 + 3) mod 16 = 33 mod 16 = **1**
- x₃ = (5 × 1 + 3) mod 16 = 8 mod 16 = **8**
- then 11, 10, 5, 12, 15, 14, 9, 0, 3, 2, 13, 4, and the 16th number is **7**, the seed again.

From there, the list starts over: 6, 1, 8, ... It goes round a circle of all 16 values 0 to 15. Three facts follow, and they hold for every generator:

- **The seed decides everything.** Seed 7 gives 6, 1, 8, 11, ... on every computer, every time. That is all a seed is: the place where the list starts.
- **Another seed starts somewhere else.** Seed 8 gives 11, 10, 5, 12, ...: the same circle, entered at another place. (With a modulus of 16, there is only one circle to enter.)
- **The list repeats.** The length of the circle is the generator's **period**. Here it is 16. With the classic constants of the book *Numerical Recipes* (a = 1,664,525, c = 1,013,904,223, m = 2³² = 4,294,967,296), the period is about 4.3 billion. Dividing by m turns each number into a decimal from 0 to 1: that is how `random()` works.

**Why it is only a toy.** An LCG has known patterns. With those constants, its lowest bit (whether the number is even or odd) alternates 0, 1, 0, 1. And neighbouring seeds start almost in the same place: in our run, the first `random()` from seed 2026 was **0.0212** and from seed 2027 **0.0216**. Real generators avoid both:

- Python's module `random` uses the **Mersenne Twister**, with a period of 2¹⁹⁹³⁷ − 1, a number of about 6,000 digits.
- NumPy's `default_rng` uses **PCG64**, which, as NumPy's documentation says, "has better statistical properties and performance" than the Mersenne Twister. It first stirs the seed through a **SeedSequence**, so seeds 2026 and 2027 give unrelated lists.
- Neither is made for secrets. NumPy's documentation warns that its generators "are not suitable for security or cryptographic purposes"; passwords and tokens come from Python's module `secrets`, which asks the operating system for unpredictable numbers.

Our toy is in [`src/scratch/numbers/randomness.py`](../../src/scratch/numbers/randomness.py) as `ToyGenerator`, clearly marked: never use it for real work.

### 3. The mean, the variance and the standard deviation

To say how much a score moves, we need numbers that describe a list of scores: where its middle is, and how spread out it is. Take eight scores (an easy example; part 7 has real ones): **2, 4, 4, 4, 5, 5, 7, 9**.

**The mean** (the average):

> x̄ = (x₁ + x₂ + … + xₙ) ÷ n

Read it as "x bar (the mean) is the sum of all n numbers divided by n". Here: (2 + 4 + 4 + 4 + 5 + 5 + 7 + 9) ÷ 8 = 40 ÷ 8 = **5**.

**The deviation** of one number is how far it lies from the mean: xᵢ − x̄ ("x i minus x bar"). Here: −3, −1, −1, −1, 0, 0, 2, 4. The deviations always add up to 0 (here −6 + 6), so their plain average says nothing about the spread. Squaring them makes every one positive and gives big deviations more weight.

**The variance** is the average squared deviation:

> variance = ((x₁ − x̄)² + (x₂ − x̄)² + … + (xₙ − x̄)²) ÷ n

Read it as "the variance is the sum of the squared deviations, divided by n". Here the squares are 9, 1, 1, 1, 0, 0, 4, 16; their sum is 32; 32 ÷ 8 = **4**.

**The standard deviation** is the square root of the variance:

> standard deviation = √variance

Read it as "the standard deviation is the square root of the variance". Here √4 = **2**.

Why the root? The variance is in the unit of the numbers **squared**. If the numbers are delivery times in days, the variance is in "days squared", which nobody can picture. The root brings it back to days: "a typical order lies about 2 days from the average". Think of the heights of a class: the mean says how tall the class is, the standard deviation how much the children differ. Two classes with the same mean of 160 cm can have standard deviations of 3 cm (all about the same) or 15 cm (some very small, some very tall).

You have met it before: the "spread" that the scaling step of 'The first model, end to end' divides by is this standard deviation.

### 4. Why a sample divides by n − 1

The formula above divides by n. It is the **population variance**: the right number when your list is **all** the numbers there are (every order of the shop). Often it is not. Thirty seeds are a few of the endless seeds we could try; a survey asks 1,000 people of a country. Such a list is a **sample**, and we want the spread of the whole **population** behind it.

For a sample, the usual formula divides by n − 1:

> sample variance s² = ((x₁ − x̄)² + … + (xₙ − x̄)²) ÷ (n − 1)

Read it as "s squared, the sample variance, is the same sum of squared deviations, divided by n minus 1". For our eight scores: 32 ÷ 7 = **4.571**, and the **sample standard deviation** s = √4.571 = **2.138**, against 4 and 2 with n.

**Why.** The deviations are measured from the sample's **own** mean, and that mean always sits in the middle of the sample: it is computed from the same numbers. So the deviations come out a little smaller than the deviations from the true mean of the population, which we do not know. Dividing by n therefore guesses too low **on average**; dividing by the slightly smaller n − 1 corrects it exactly. (Another way to see it: once you know the mean, the last deviation is fixed, because all of them add up to 0. Only n − 1 deviations are free to vary; they are called the **degrees of freedom**.) The correction is named after the astronomer Friedrich Bessel: **Bessel's correction**.

**We measured it with dice.** A fair die (1 to 6) has a population variance of exactly 35/12 = **2.9167**. Our lab drew 200,000 samples of 3 rolls each, computed the variance of each sample both ways, and averaged:

| Formula | Average of 200,000 sample variances | True variance of a die |
|---|---|---|
| divide by n = 3 | **1.9426** (two thirds of the truth) | 2.9167 |
| divide by n − 1 = 2 | **2.9138** | 2.9167 |

With 3 numbers, dividing by n gives two thirds of the truth on average (2 ÷ 3 × 2.9167 = 1.944). With 1,000 numbers, the difference is a tenth of a percent, and it hardly matters.

**The trap: libraries disagree on the default.** NumPy calls the number taken from n `ddof` ("delta degrees of freedom"):

| Call | Divides by | Our 8 scores |
|---|---|---|
| `np.std(x)` or `np.std(x, ddof=0)` | n | 2.0 |
| `np.std(x, ddof=1)` | n − 1 | 2.138 |
| pandas `Series.std()` | n − 1 (pandas' default is `ddof=1`) | 2.138 |
| Python `statistics.pstdev(x)` / `statistics.stdev(x)` | n / n − 1 | 2.0 / 2.138 |
| scikit-learn `StandardScaler` | n (its documentation: "equivalent to `numpy.std(x, ddof=0)`") | 2.0 |

The same column gives 2.0 in NumPy and 2.138 in pandas. Neither is wrong: they answer different questions. Say which one you report. For scores over seeds, use the sample version (n − 1): the seeds are a sample.

### 5. Controlling randomness in real code

Every library has its own generator, and each one must be seeded. What each needs:

- **Python's `random`:** `random.seed(56)` seeds the one hidden generator of the module that `random.random()`, `random.shuffle()` and `random.choice()` share. Better: `rng = random.Random(56)`, a generator of your own.
- **NumPy, the modern way:** `rng = np.random.default_rng(56)`, then `rng.random(3)`, `rng.integers(...)`, `rng.permutation(...)`, `rng.choice(...)`. In our run, `np.random.default_rng(56).random(3)` gave `[0.72612605 0.01690281 0.98080107]` twice; seed 57 gave other numbers. You pass `rng` to every function that needs randomness, so it is visible who draws from it.
- **NumPy, the old way:** `np.random.seed(56)` seeds **one global generator** (called `RandomState`, a Mersenne Twister) that `np.random.rand()` and every library that calls it share. It is still there for old code, and NumPy's documentation recommends moving to `Generator` "as you can". The danger: any code that draws from the shared generator, including a library you did not write, moves your numbers along. Add one library call that takes a random number, and every number after it changes, although your seed did not.
- **scikit-learn:** every function or model with randomness takes `random_state`. Pass a whole number: `train_test_split(orders, test_size=18_603, random_state=0)`. Without it, scikit-learn draws from NumPy's global generator, and each run differs. Some models have no randomness at all: `LogisticRegression` with its default solver (scikit-learn 1.10 picks `lbfgs` here) ignores `random_state`; its documentation says it is used only by the solvers `sag`, `saga` and `liblinear`.
- **PyTorch:** `torch.manual_seed(56)`. PyTorch's documentation: "You can use torch.manual_seed() to seed the RNG for all devices (both CPU and CUDA)" (RNG = random number generator; CPU = the processor, CUDA = the graphics cards). The program that feeds examples to training, the `DataLoader`, runs helper processes that need their own seeds: the documentation shows a `worker_init_fn` that seeds them and a seeded `torch.Generator` passed as `generator`. ('The training loop, properly' uses both.)
- **Python's hash seed:** Python mixes a random value, chosen at each start, into the hash of text ('How fast is your code?'). So the order in which a set of words comes out changes from run to run: three runs of the same line printed `['refund', 'kettle', 'seller', 'parcel', 'late']`, `['refund', 'late', 'parcel', 'kettle', 'seller']` and `['kettle', 'refund', 'late', 'parcel', 'seller']`. Code that loops over a set of text and does something order-dependent (picks the first, builds a list) is not repeatable. Sort first, or set the environment variable `PYTHONHASHSEED=0` before Python starts.

**Two helpers in our module.** `seed_everything(seed)` seeds Python's `random` and NumPy's old global generator, and returns a fresh `np.random.default_rng(seed)`; code that uses PyTorch adds `torch.manual_seed(seed)` (our scratch library imports no PyTorch). `spawn_generators(seed, count)` gives **one generator per job** (one for the split, one for the sample of rows, one for the model), all built from one seed with NumPy's `SeedSequence(seed).spawn(count)`. Then drawing one more number for the split does not shift the numbers of the model, and one seed in a log file still rebuilds all of them.

**Write the seed down.** A seed that is not saved next to the result is as good as no seed. Store it with the code version, the data version and the settings ('Which model is the real one? A registry').

### 6. What a seed cannot fix

Seeding fixes which random numbers you get. It does not fix the **arithmetic**, and on a graphics card the arithmetic is not always done in the same order.

**Adding in another order gives another answer.** A computer stores decimals with a fixed number of digits (**floating-point numbers**), so every addition rounds. In Python, `(0.1 + 0.2) + 0.3` is `0.6000000000000001`, and `0.1 + (0.2 + 0.3)` is `0.6`. Our lab added the same 1,000,000 decimals of 4 bytes each (**float32**, about 7 correct digits): in their order the sum was **499,960.25**, shuffled **499,960.22**; with 8-byte numbers (**float64**) it is 499,960.2306. The same numbers, two sums.

**A graphics card adds in parallel.** Thousands of small workers add pieces of a sum at the same time. Some operations let them add their results into one place in whatever order they finish (**atomic** additions), and that order can change from run to run. Here is what PyTorch's documentation (version 2.16, read on 2026-12-26) and NVIDIA's documentation say about it:

- PyTorch's first sentence on the subject: "Completely reproducible results are not guaranteed across PyTorch releases, individual commits, or different platforms. Furthermore, results may not be reproducible between CPU and GPU executions, even when using identical seeds."
- **cuDNN benchmarking** (cuDNN is NVIDIA's library for convolutions, a layer of image models): with `torch.backends.cudnn.benchmark = True`, PyTorch tries several ways of computing and keeps the fastest, which can differ from run to run. Set it to `False` for repeatable runs, "possibly at the cost of reduced performance".
- **`torch.use_deterministic_algorithms(True)`** makes PyTorch use a repeatable way of computing wherever one exists, and **raise an error** for an operation that has none. The list in PyTorch 2.14, our version, includes `torch.nn.NLLLoss` on a graphics card and the backward pass of `AdaptiveAvgPool2d`.
- **cuBLAS** (NVIDIA's library for matrix products): its documentation says results can differ when several streams of work run at once, and lists the setting `CUBLAS_WORKSPACE_CONFIG=:4096:8` (about 24 MB more memory) or `:16:8` (may be slower) to keep them repeatable.
- **Not only graphics cards:** a processor that adds with many threads can also change the order, and a newer library version may compute a sum another way.

So on a graphics card: seed everything, switch on the deterministic settings when you need exact repeats (for a test or a bug hunt), and accept tiny differences otherwise. Language model servers show the same effect: a server that batches your request with other users' requests changes the order of the additions, and even at temperature 0 a reply can change ('Tokens and generation'). 'Is the difference real?' measures it on the assistant.

This page uses no graphics card. Everything in it runs on the processor, and every score of part 7 was the same, to the last digit, in four runs.

### 7. How much does the score move? 30 seeds on the late-delivery model

The score is the one of 'The first model, end to end': sort the exam orders by the model's probability of "late", take the **riskiest 5%** (930 orders), and count the late orders among them. The first model catches **76 of 672**, 11.31%, and it catches 76 every time: its logistic regression has no randomness. So we added randomness in three places, one at a time, tried one cure (D), and ran each with the seeds 0 to 29:

- **A, a random split.** `train_test_split(..., random_state=seed)` picks another exam of 18,603 orders for each seed. (A random split leaks the future for our orders, as 'Look before you model' showed; here it only shows how much the choice of exam moves the score.)
- **B, a random sample of the training orders.** The split by time stays; the model learns from 10,000 of the 77,867 training orders, picked with the seed.
- **C, the model's own randomness.** The same data and the same split; the logistic regression is trained by **stochastic gradient descent** (SGD: learning from one example at a time, in a random order, 'Batches, noise and bumpy ground'), with scikit-learn's `SGDClassifier(loss="log_loss", random_state=seed)`. The seed only decides the order in which it visits the orders.
- **D, as C, with `average=True`**: SGD keeps the average of its weights over all its steps, instead of the weights after its last step.

| Experiment | Caught: mean | Standard deviation | Smallest | Largest | Share caught: mean ± standard deviation |
|---|---|---|---|---|---|
| first model, no randomness | 76 | 0 | 76 | 76 | 11.31% |
| A: random split | 142.80 (of 1,203 to 1,326 late) | 8.11 | 129 | 160 | 11.29% ± 0.60% |
| B: 10,000 random training orders | 72.97 | 4.01 | 65 | 80 | 10.86% ± 0.60% |
| C: SGD | 81.00 | **25.57** | **63** | **168** | 12.05% ± 3.80% |
| D: SGD with `average=True` | 70.67 | 1.18 | 69 | 73 | 10.52% ± 0.18% |

The standard deviations are sample standard deviations (n − 1): 30 seeds are a sample of all seeds. (A random exam mixes all months and holds about 1,270 late orders instead of 672, so compare experiment A by its share.)

What to read in it:

- **The split and the sample move the score by about 0.6 percentage points** (one standard deviation), and the worst and best of 30 seeds lie about 2.2 to 2.3 points apart (B: 9.67% to 11.90%, or 65 to 80 caught). A change that improves the score by less than that may be nothing but another shuffle.
- **SGD that stops early moves it most.** Over the 30 seeds it stopped after 8 to 10 epochs, when the loss improved by less than 0.001 for five epochs in a row (scikit-learn's default). Where it stopped depends on the order of the last few thousand steps. Seed 22 caught **63**, seed 21 caught **168**: from 17% worse than the first model to 2.2 times better, with the same code and the same data.
- **The lucky seed is not a better model.** Look inside (lab part 8). The loss on the training orders, the number training makes small, was 0.2595 for the first model, 0.2600 for seed 22 and **0.2638** for seed 21: seed 21 fits the training orders **worst** of the three. Its weights (one number per input, after scaling) are +0.31 for distance and −0.61 for the promised days, against +0.50 and −0.45 for the first model. The exam months (June to August 2018) were calmer than the training months ('Look before you model'), and by chance that balance ranked them better. Choosing seed 21 because of its exam score would be tuning on the exam.
- **Averaging calms SGD down.** With `average=True`, the standard deviation fell from 25.57 to **1.18** caught (69 to 73), and the 31 trainings took about as long (3.2 s for both in our last run).
- **One seed per method is not a comparison.** With seed 0, SGD caught 64 and "loses" to the first model by 12; with seed 21 it "wins" by 92. Over 30 seeds it averages 81 with a standard deviation of 25.6. That is the honest picture.

### 8. What to do about it

When two runs of the same training give different scores:

1. **Find the randomness.** List every place that draws random numbers: splits, samples, the order of examples, starting values, dropout, sampling of tokens, threads and graphics card operations.
2. **Fix it and write it down.** Seed every generator (one generator per job is best), and save the seeds with the code version, the data version and the settings. Check by running twice: the same score, to the last digit, on the same machine.
3. **Measure the luck.** Run the experiment with several seeds (we used 30; 5 to 10 is common when training is expensive), and report the mean, the standard deviation, the smallest and the largest score. Never only the best seed.
4. **Compare like with like.** Compare two versions over the same seeds and the same exam. A difference smaller than the seed-to-seed spread is not yet a finding. How sure you can be is a question of statistics: 'Is the difference real?' puts a range around a score by drawing the data again and again (the bootstrap), and 'Averages become bell-shaped' builds a **confidence interval** from a formula. 'p-values and two kinds of error' says when a difference counts as real.
5. **Make the method less shaky.** Averaging the weights (D) shrank the spread from 25.57 to 1.18 in our runs. Training until the model really stops improving, and more data, are the other usual cures.
6. **On a graphics card,** switch on the deterministic settings of part 6 when you need exact repeats, and expect tiny differences otherwise.

For Kenji: his colleague's eight extra orders are about two standard deviations of experiment B (8 ÷ 4.01) and a third of one of experiment C (8 ÷ 25.57). Before anyone believes it, both versions must be run over the same set of seeds.

### Key terms

| Term | Meaning |
|---|---|
| **Random number generator** | A program that computes a long list of numbers that look random; also called a pseudo-random number generator |
| **Seed** | The number a generator starts from; the same seed gives the same list of numbers |
| **State of a generator** | The number a generator remembers between two calls; each call moves it on |
| **Linear congruential generator** | The oldest generator: next = (a × current + c) mod m; our `ToyGenerator`, a toy only |
| **Period** | How many numbers a generator gives before its list repeats: 16 for our tiny toy, 2¹⁹⁹³⁷ − 1 for the Mersenne Twister |
| **Mersenne Twister** | The generator of Python's `random` and of NumPy's old global `np.random` functions |
| **PCG64** | The generator behind NumPy's `default_rng` |
| **Reproducibility** | Running the same code on the same data again gives the same result |
| **Sampling** | Picking some items from a larger set, at random; also, drawing a random value by its probability |
| **Mean** | The average: the sum divided by the count |
| **Deviation** | How far one number lies from the mean: number − mean |
| **Variance** | The average squared deviation; population version divides by n, sample version by n − 1 |
| **Standard deviation** | The square root of the variance: the typical distance from the mean, in the unit of the numbers |
| **Population and sample** | All the numbers there are, and some of them picked from it |
| **Bessel's correction** | Dividing by n − 1 instead of n for a sample, so the variance is right on average |
| **ddof** | NumPy's "delta degrees of freedom": what is taken from n before dividing (0 or 1) |
| **Floating-point number** | A decimal stored with a fixed number of digits, so every operation rounds (float32: about 7 digits, float64: about 16) |
| **Deterministic algorithm** | A way of computing that gives exactly the same result every time on the same input |

### Common mistakes

- Seeding nothing, and comparing two runs that differ only by luck.
- Seeding NumPy's old global generator with `np.random.seed()` and assuming the numbers are fixed, while a library also draws from it. Use `np.random.default_rng(seed)` and pass the generator along.
- Forgetting one generator: Python's `random`, NumPy, scikit-learn's `random_state`, PyTorch, and the `DataLoader`'s helper processes each need their seed.
- Reporting the best of several seeds. Seed 21 caught 168 late orders; the mean over 30 seeds was 81.
- Comparing two versions with one seed each. Use the same set of seeds for both, and report the mean and the standard deviation.
- Mixing up `np.std` (divides by n) and pandas' `.std()` (divides by n − 1): 2.0 and 2.138 for the same eight numbers.
- Computing the variance with the one-pass shortcut mean(x²) − mean(x)² on large numbers: on four numbers near one billion it gave **−128** on our server, a negative variance, while the true answer is 22.5. Subtract the mean first, then square.
- Expecting bit-for-bit equal results on a graphics card, across library versions, or between the processor and a graphics card. PyTorch's documentation promises none of them.
- Looping over a Python set of text and expecting the same order next run.
- Using a toy generator, or any `random` module, for passwords. Use `secrets`.

### Read more

- PyTorch documentation, [*Reproducibility*](https://docs.pytorch.org/docs/stable/notes/randomness.html): seeds, cuDNN benchmarking, `torch.use_deterministic_algorithms`, and the `DataLoader`'s helper processes.
- NumPy documentation, [*Random sampling*](https://numpy.org/doc/stable/reference/random/index.html): `default_rng`, PCG64, seeds, the legacy `RandomState`, and parallel streams with `SeedSequence`.
- Python documentation, [*random*](https://docs.python.org/3/library/random.html): the Mersenne Twister, `random.seed` and `random.Random`, and the warning to use `secrets` for security.
- scikit-learn, [*Common pitfalls and recommended practices*](https://scikit-learn.org/stable/common_pitfalls.html#controlling-randomness): the section "Controlling randomness" on `random_state`.
- NVIDIA, [*cuBLAS: results reproducibility*](https://docs.nvidia.com/cuda/cublas/index.html#results-reproducibility): when matrix products on a graphics card can differ, and `CUBLAS_WORKSPACE_CONFIG`.
- Wikipedia, [*Bessel's correction*](https://en.wikipedia.org/wiki/Bessel%27s_correction) and [*Linear congruential generator*](https://en.wikipedia.org/wiki/Linear_congruential_generator): the proof of n − 1, and the history and weaknesses of the toy.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Step 3 reads the shop's database (the PostgreSQL container `orbit-postgres` must be running, with the shop loaded as in 'Meet the data: load the shop into Postgres'); it only reads and changes nothing, so there is nothing to undo.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/056-randomness-you-can-repeat/`](../../gym/056-randomness-you-can-repeat/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/numbers/randomness.py`](../../src/scratch/numbers/randomness.py) (`src/scratch/` is the project's library of ideas built by hand, using only NumPy). This page also has a measurement script, in [`labs/056-randomness-you-can-repeat/`](../../labs/056-randomness-you-can-repeat/): the experiment of theory part 7 needs the late-delivery model, which is not part of the scratch library.

### 1. Fill the three gaps (5 min)

Open [`gym/056-randomness-you-can-repeat/task.py`](../../gym/056-randomness-you-can-repeat/task.py). Its top explains every word. `standard_deviation()` and `ToyGenerator.random()` are given. Three places are marked `# YOUR CODE`:

1. **`mean(values)`**: one line, the sum (`np.sum`) divided by the count (`values.size`).
2. **`variance(values, ddof)`**: the **deviations** (each number minus the mean, theory part 3), the sum of their squares, divided by `n - ddof` (n for the population, n − 1 for a sample, part 4).
3. **`ToyGenerator.next_int()`**: the formula of the linear congruential generator, next = (multiplier × state + increment) mod modulus (part 2). In Python, mod is `%`. Store the result in `self.state` before you return it: the state is what the generator remembers.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/056-randomness-you-can-repeat
```

Before you write anything, all 10 tests fail. They use the eight scores of the theory (mean 5, variance 4 or 4.571), compare your functions with NumPy's `np.mean`, `np.var` and `np.std` with `ddof=0` and `ddof=1` on random numbers, and check the toy generator on the list of part 2 (6, 1, 8, 11, 10, ...). When you see `10 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Your functions on the page's examples (1 min)

```bash
uv run python gym/056-randomness-you-can-repeat/task.py
```

What we got:

```
scores: [2, 4, 4, 4, 5, 5, 7, 9]
mean                        = 5.0 (page: 5.0)
variance, divide by n       = 4.0 (page: 4.0)
variance, divide by n - 1   = 4.5714 (page: 4.5714)
standard deviation (n)      = 2.0 (page: 2.0)
standard deviation (n - 1)  = 2.1381
toy generator, seed 7: [6, 1, 8, 11, 10, 5, 12, 15, 14, 9, 0, 3, 2, 13, 4, 7, 6]
toy generator, seed 7: [6, 1, 8, 11, 10, 5, 12, 15, 14, 9, 0, 3, 2, 13, 4, 7, 6]
toy generator, seed 8: [11, 10, 5, 12, 15, 14, 9, 0, 3, 2, 13, 4, 7, 6, 1, 8, 11]
toy random(), seed 2026: [0.0212, 0.0444, 0.0385, 0.663]
toy random(), seed 2026: [0.0212, 0.0444, 0.0385, 0.663]
toy random(), seed 2027: [0.0216, 0.1351, 0.7232, 0.7]
```

What to look at:

- **Seed 7, twice:** the same 17 numbers, and the 16th is 7, the seed: the circle closes, and the 17th number, 6, starts it again.
- **Seed 8:** the same circle, entered at 11.
- **Seeds 2026 and 2027** with the full-size constants: the same seed gives the same decimals, but the first decimals of the two neighbouring seeds are almost equal (0.0212 and 0.0216). That is the weakness of the toy that real generators remove by stirring the seed first.

### 3. Measure the seeds (2 min)

```bash
uv run python labs/056-randomness-you-can-repeat/seeds.py
```

[`seeds.py`](../../labs/056-randomness-you-can-repeat/seeds.py) is the lab script of this page (its top lists what it does). It loads the delivered orders and their three inputs once, then trains the late-delivery model 128 times: twice without randomness, 31 times in each of the four experiments of theory part 7 (seeds 0 to 29, and seed 0 again to check that it repeats), and twice more to look inside experiment C. Its summaries come from `summarize()` in the scratch module. It took 11.7 to 15.7 seconds inside the script in four runs (median 13.3 s; other people share our server). What it printed, shortened:

```
=== Part 1: same seed, same numbers ===
toy generator, seed 7: [6, 1, 8, 11, 10, 5, 12, 15]
np.random.default_rng(56).random(3): [0.72612605 0.01690281 0.98080107]
np.random.default_rng(56).random(3): [0.72612605 0.01690281 0.98080107]
np.random.default_rng(57).random(3): [0.6841667  0.46831197 0.84123367]
sum of the same 1,000,000 float32 numbers: in order 499960.25, shuffled 499960.22, in float64 499960.2306

=== Part 2: why the sample variance divides by n - 1 ===
true variance of one die: 35/12 = 2.9167
average of 200,000 sample variances, divide by n = 3    : 1.9426
average of 200,000 sample variances, divide by n - 1 = 2: 2.9138

=== Part 3: the first model, no randomness, trained twice ===
run 1: caught 76 of 672 late exam orders (11.31%)
run 2: caught 76 of 672 late exam orders (11.31%)
weights (distance, weight, promised days) +0.50, +0.09, -0.45; training log loss 0.2595

=== Part 5: experiment B: split by time, 10,000 training orders picked with the seed ===
caught per seed: [67, 67, 77, 80, 69, 70, 69, 69, 65, 75, 72, 76, 69, 72, 70, 78, ...]
      caught: mean 72.97, std 4.01, min 65.00, max 80.00  (30 seeds)
share caught: mean 10.86%, std 0.60%, min 9.67%, max 11.90%  (30 seeds)
seed 0 run a second time: 67 caught, the same as the first time: True

=== Part 6: experiment C: split by time, all training orders, SGD with the seed ===
caught per seed: [64, 67, 68, 73, 145, 74, 73, 90, 127, 65, 75, 64, 77, 76, 64, 87, ...]
      caught: mean 81.00, std 25.57, min 63.00, max 168.00  (30 seeds)

=== Part 8: experiment C, the seeds with the lowest and the highest score ===
seed 22: caught 63, stopped after 10 epochs
  weights (distance, weight, promised days) +0.51, +0.06, -0.35; training log loss 0.2600
seed 21: caught 168, stopped after 9 epochs
  weights (distance, weight, promised days) +0.31, +0.04, -0.61; training log loss 0.2638
```

The full output is in [`results.md`](../../labs/056-randomness-you-can-repeat/results.md). **Your numbers must be the same as ours**, to the last digit, apart from the times: every random choice starts from a fixed seed, and nothing runs on a graphics card. If one differs, you found a source of randomness that is not under control (or another version of a library: theory part 6). Try fewer seeds, `--seeds 10`, and see how the mean and the standard deviation of each experiment change when they rest on fewer runs.

### 4. See three facts yourself (1 min)

```bash
uv run python -c "print(list({'refund','parcel','kettle','late','seller'}))"
uv run python -c "print(list({'refund','parcel','kettle','late','seller'}))"
PYTHONHASHSEED=0 uv run python -c "print(list({'refund','parcel','kettle','late','seller'}))"
uv run python -c "print((0.1 + 0.2) + 0.3, 0.1 + (0.2 + 0.3))"
uv run python -c "import torch; torch.manual_seed(0); print(torch.rand(3)); torch.manual_seed(0); print(torch.rand(3)); print(torch.rand(3))"
```

- The first two lines usually print the five words in different orders (hash randomization); with `PYTHONHASHSEED=0` the order is the same in every run (ours: `['refund', 'kettle', 'parcel', 'seller', 'late']`).
- The fourth prints `0.6000000000000001 0.6`: the order of additions changes the last digit.
- The last uses PyTorch (`torch`, the library for neural networks) on the processor: after `torch.manual_seed(0)`, `torch.rand(3)` gave `[0.4963, 0.7682, 0.0885]` both times; the third call, without a new seed, gave `[0.1320, 0.3074, 0.6341]`, because the generator's state had moved on.

### 5. The tests (1 min)

```bash
uv run pytest tests/test_scratch_numbers_randomness.py
```

[`tests/test_scratch_numbers_randomness.py`](../../tests/test_scratch_numbers_randomness.py) compares the finished module with NumPy (`np.mean`, `np.var` and `np.std` with `ddof=0` and `ddof=1`) and with Python's `statistics` module (`pvariance`, `variance`, `pstdev`, `stdev`), on lists of 2 to 5,000 numbers. It also checks the facts of the theory: the toy's circle of 16, its formula with the full-size constants, its alternating lowest bit, that its decimals average 1/2 with a variance of 1/12 (the variance of an even spread from 0 to 1), that n − 1 is right on average for dice, that the two-pass variance keeps its digits where the shortcut does not, and that the helpers repeat. On our server: `19 passed` in under a second.

### What you built

- The mean, the variance with `ddof` and the step of a toy generator, written by you: [`gym/056-randomness-you-can-repeat/task.py`](../../gym/056-randomness-you-can-repeat/task.py)
- The finished module of the library of ideas built by hand, with the summary of a seed experiment and the helpers for repeatable runs: [`src/scratch/numbers/randomness.py`](../../src/scratch/numbers/randomness.py), tested against NumPy and Python's `statistics` in [`tests/test_scratch_numbers_randomness.py`](../../tests/test_scratch_numbers_randomness.py)
- A measurement of the late-delivery model over 30 seeds, which repeats to the last digit: [`labs/056-randomness-you-can-repeat/seeds.py`](../../labs/056-randomness-you-can-repeat/seeds.py), results in [`results.md`](../../labs/056-randomness-you-can-repeat/results.md)
- An answer for Kenji: with every seed fixed, the model gives the same score on every run. By chance alone, the share caught moves by about 0.6 percentage points (standard deviation) when the split or the training sample changes, and by 3.8 points with SGD that stops early (63 to 168 caught). Eight extra orders from one run prove nothing: both versions must run over the same seeds, and the difference must be compared with the spread.

## Quiz after

Ten questions about what you just did and saw. A few words used in them: a **seed** is the number a random number generator starts from; the **variance** is the average squared distance of numbers from their mean, and the **standard deviation** its square root; **caught** means the late orders among the riskiest 5% of the 18,603 exam orders of the late-delivery model. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** The scores 2, 4, 4, 4, 5, 5, 7, 9 are a sample. What is their sample variance (divide by n − 1)?

- A. 2.0
- B. 4.0
- C. 4.571
- D. 5.0

**Your answer:**

**2.** Why does the sample variance divide by n − 1 and not by n?

- A. The deviations are measured from the sample's own mean, which sits in its middle, so they come out a little small; dividing by n would guess too low on average (dice: 1.94 instead of 2.92)
- B. The first number of a sample is always ignored
- C. Dividing by n − 1 makes the variance smaller and so safer
- D. It is only a habit; n and n − 1 give the same result on average

**Your answer:**

**3.** A linear congruential generator computes next = (5 × current + 3) mod 16. The seed is 7. What is its first number?

- A. 1
- B. 3
- C. 6
- D. 38

**Your answer:**

**4.** In experiment C (SGD), seed 21 caught 168 late orders, while the first model catches 76. A colleague wants to ship SGD with seed 21. What is wrong with that?

- A. Nothing: seed 21 found a better model, and the exam proves it
- B. Seed 21 must be run on a graphics card to give the same result
- C. SGD cannot be used for logistic regression
- D. Seed 21 was chosen by its exam score, which is tuning on the exam; it fit the training orders worst (log loss 0.2638), and over 30 seeds SGD averaged 81 with a standard deviation of 25.6

**Your answer:**

**5.** Why is `rng = np.random.default_rng(56)` safer than `np.random.seed(56)`?

- A. `default_rng` gives your code its own generator, which you pass along; `np.random.seed` seeds one global generator that any library can draw from, which shifts your numbers
- B. `np.random.seed` does not work in NumPy 2
- C. `default_rng` gives truly random numbers, without a formula
- D. `np.random.seed` only accepts seeds below 100

**Your answer:**

**6.** On a graphics card, with every seed fixed, two runs of the same training differ in the last digits. Why, and what helps?

- A. The seeds wear out after the first run; seed again with a new number
- B. Graphics cards cannot store decimals
- C. The graphics card is broken and must be replaced
- D. Some operations add numbers in parallel, in an order that can change, and floating-point additions round differently in another order; `torch.use_deterministic_algorithms(True)` and `cudnn.benchmark = False` make runs repeatable, sometimes slower

**Your answer:**

**7.** In experiment B, the 30 seeds caught a mean of 72.97 late orders, with a standard deviation of 4.01 (from 65 to 80). A change to the model, run once, caught 75 instead of 72. What do you conclude?

- A. The change is better by 3 orders, so ship it
- B. The change is worse, because 75 is above the mean
- C. The change makes the model random
- D. Nothing yet: 3 orders is less than one standard deviation of the seeds' own spread; run both versions over the same seeds and compare their means

**Your answer:**

**8.** Delivery times in days have a variance of 16 days squared. Why do people usually report the standard deviation, 4 days, instead?

- A. The square root brings the spread back to the unit of the numbers, days, which a person can picture
- B. The standard deviation is always smaller, so the data looks better
- C. The variance cannot be computed for days
- D. The standard deviation does not depend on the mean, and the variance does

**Your answer:**

**9.** The same column gives 2.0 with `np.std(x)` and 2.138 with pandas' `x.std()`. Which one is wrong?

- A. pandas, because NumPy is the reference
- B. Neither: NumPy divides by n by default and pandas by n − 1; pass `ddof` to choose, and say which one you report
- C. NumPy, because it skips the last number
- D. Both, because the true answer is in between

**Your answer:**

**10.** After `torch.manual_seed(0)`, `torch.rand(3)` gave `[0.4963, 0.7682, 0.0885]`. The next `torch.rand(3)`, without a new seed, gave `[0.1320, 0.3074, 0.6341]`. Why other numbers?

- A. PyTorch forgets the seed after one call
- B. The generator keeps a state that moves on with every draw; the seed fixes the whole list, not each draw, so the second call reads further down the same list
- C. The processor added the numbers in another order
- D. `torch.rand` uses the clock instead of the seed after the first call

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Seed:** the number a random number generator starts from; the same seed gives the same "random" numbers.
- **Reproducibility:** running the same code on the same data again gives the same result.
- **Standard deviation:** the typical distance of numbers from their mean, the square root of the variance.

### Machine learning

**1. Two runs of the same training give different scores. Why, and what do you do about it?**

*Think of every place that draws random numbers, of what a seed fixes and what it cannot fix, and of how you measure the luck before you compare two versions.*

**2. What is a random seed, and how does a computer make random numbers?**

*Think of a formula with a state, of the circle of 16 numbers, and of why real generators are better than the toy.*

**3. What is the difference between the population variance and the sample variance? Why n − 1?**

*Think of the deviations from the sample's own mean, of the dice, and of the defaults of NumPy and pandas.*

**4. How do you make a PyTorch training run reproducible, and what can still differ on a GPU?**

*Think of the seeds of each library, the helper processes of the data loader, cuDNN, the deterministic mode, and the order of additions. A GPU is a graphics card.*

### Python

**5. Write a function that returns the variance of a list of numbers, without NumPy. What can go wrong?**

*Think of the two formulas (n and n − 1), of an empty or one-element list, and of the shortcut that gave −128.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: its ideas come back in the bank questions of later iterations, such as 'Is the difference real?' (scores that move by chance, and models that do not answer the same way twice), 'Which model is the real one? A registry' (rebuilding a model months later) and 'Statistics on a stream' (the mean and the variance of numbers that keep arriving).

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 056 | [Randomness you can repeat](phase-05-numbers-and-gradients/056-randomness-you-can-repeat.md) | Scratch | 6/10 | 9/10 | 2027-03-02 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column). A row there always says what it was compared with; here, the same model with and without randomness:

```
| N | 056 · Randomness you can repeat | Late-delivery model, late orders caught in the riskiest 5% of the exam (of 672), over 30 seeds; summaries by scratch.numbers.randomness | random 10,000 training orders: mean 72.97, standard deviation 4.01, 65 to 80; SGD: mean 81.00, standard deviation 25.57, 63 to 168; SGD with averaged weights: 70.67, 1.18 | the first model, no randomness: 76 on every run; every seed repeats to the last digit | `uv run python labs/056-randomness-you-can-repeat/seeds.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 056: randomness you can repeat"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Look before you model'. A random split shuffles the rows with the seed and cuts off the first 18,603 as the exam. Another seed shuffles differently, so another set of orders lands in the exam, and by chance it holds 1,253 late orders instead of 1,270. This iteration measures exactly that: how much the score moves when only the seed changes.
*Why not the others:* A: the data did not change; the same seed gives the same split again. B: the size was fixed at 18,603 both times. C: no seed is better or worse in itself; it only picks another shuffle.

**2. A.** Taught in 'Look before you model', theory part 7 (rule 2: you do not tune by the exam). When the exam picks the winner among ten versions, part of the winner's score is the luck of being picked. The score is then too good, and real use disappoints. A separate validation set does the choosing ('An honest exam: validation'). Choosing a seed by its exam score is the same mistake.
*Why not the others:* B: scoring reads no database. C: 18,603 orders are plenty to compute a score. D: the versions never trained on the exam orders; the problem is the choice, not the training.

**3. D.** Taught in 'The first model, end to end'. A random pick of a share s of the orders catches on average s × the late orders: 0.10 × 672 = 67.2. The first model's riskiest 10% held 143, about 2.1 times as many.
*Why not the others:* A: 6.7 is the expected catch of the riskiest 1%. B: 33.6 is that of 5%. C: 37.2 is 2% of 1,860, a mix of numbers that means nothing here.

**4. C.** Taught in 'The first model, end to end'. `StandardScaler` computes (value − average) ÷ spread, with the average (608.58 km) and the spread (591.79 km) of the training distances. The spread is the standard deviation that this iteration computes by hand. 2.57 means "2.57 typical spreads above the average": a long trip.
*Why not the others:* A: that would be value ÷ average. B: the scaled distance is an input, not a probability. D: it is not a position in a sorted list.

**5. A.** Taught in 'The first prediction'. The formula gives the expected accuracy, the average over endless random guesses. One run of guesses, picked with one seed, lands a little off it: 87.34% instead of 87.38%. Another seed would land elsewhere nearby; this iteration measures how far such runs spread.
*Why not the others:* B: the formula is right; the run is one draw. C: no dates are involved in a random guess. D: the guess used its seed, which is why 87.34% can be repeated.

**6. B.** Taught in 'How fast is your code?'. Python mixes a random value, chosen at each start, into the hash of text, so that attackers cannot plan collisions. The slot of a word in a set depends on its hash, so the order in which a set gives its words back changes between runs. `PYTHONHASHSEED=0` fixes the value; this page uses that as one of the hidden sources of randomness.
*Why not the others:* A: sets do not sort. C: nothing is read from the disk. D: sets keep all their items.

**7. B.** Taught in 'Tokens and generation'. With sampling, the next token is drawn at random by its probability, after the temperature and top-p have shaped the chances. Different draws pick different tokens, and the texts drift apart from there. A fixed seed would repeat one of the three runs.
*Why not the others:* A: the model's weights do not change while it answers. C: the card did not make mistakes; the randomness is on purpose. D: dividing by the temperature never changes the order of the tokens, only how far apart their chances are.

**8. C.** Taught in 'The first model, end to end'. When two orders have exactly the same probability, a sort that is not stable may put them in either order, and the riskiest 930 could change from run to run. `kind="stable"` keeps ties in their original order, so the same input always gives the same result. It is one more way of making a result repeatable without any seed.
*Why not the others:* A: stability is about ties, not speed. B: the minus sign in `-probabilities` puts the largest first. D: sorting does not change the numbers.

**9. A.** Taught in 'How a language model works'. A model starts as billions of random numbers, and training adjusts them until the predictions are good. Other random starting numbers give a slightly different trained model: one of the sources of randomness of this page.
*Why not the others:* B: all zeros would make every part of the model learn the same thing; random starts break that symmetry ('Where to start: initialization'). C: nobody copies numbers from a dictionary; the numbers are learned. D: token IDs are the input, not the model's numbers.

**10. B.** Taught in 'Window functions: ranking'. `LIMIT 3` cuts the list after three rows, even in the middle of a tie, so which three of the five states appear is luck. `FETCH FIRST 3 ROWS WITH TIES` keeps every row that ties with the third one: all five. Results that depend on the order of ties are a cousin of results that depend on a seed.
*Why not the others:* A: ties are allowed; nothing fails. C: `LIMIT` and `WITH TIES` differ exactly on ties. D: `WITH TIES` returns every tied row, so there is nothing left to pick.

### Answers: quiz after

**1. C.** The mean is 5, the squared deviations add up to 32, and the sample variance is 32 ÷ (8 − 1) = 32 ÷ 7 = **4.571**. The population variance would be 32 ÷ 8 = 4.0.
*Why not the others:* A: 2.0 is the population standard deviation, √4. B: 4.0 divides by n, not n − 1. D: 5.0 is the mean.

**2. A.** The sample's own mean is computed from the same numbers, so it sits in their middle and the deviations from it are a little smaller than from the true mean. Dividing by n then guesses too low on average; n − 1 corrects it (Bessel's correction). Our 200,000 samples of 3 dice averaged 1.9426 with n and 2.9138 with n − 1; the truth is 2.9167.
*Why not the others:* B: every number counts; only the divisor changes. C: dividing by a smaller number makes the variance larger, not smaller. D: the dice show a clear difference with small samples.

**3. C.** (5 × 7 + 3) mod 16 = 38 mod 16 = **6**, because 38 = 2 × 16 + 6. Then 1, 8, 11, 10, ... until the 16th number is 7 again.
*Why not the others:* A: 1 is the second number. B: 3 is the increment. D: 38 is the number before taking the remainder.

**4. D.** Seed 21 was picked because its exam score was the best of 30: that is tuning on the exam, and its 168 includes the luck of the pick. Inside, it fit the training orders worst of the three models compared (log loss 0.2638, against 0.2595 for the first model), and its weights happened to rank the calmer exam months well. Over 30 seeds, SGD caught 81 on average, with a standard deviation of 25.6; with averaged weights, 70.7 with 1.2.
*Why not the others:* A: an exam score used to choose is no longer an honest exam. B: everything ran on the processor and repeats exactly; the issue is the choice, not the hardware. C: `SGDClassifier(loss="log_loss")` trains a logistic regression.

**5. A.** `default_rng` returns a generator of your own, which you hand to the code that needs it, so nothing else draws from it unseen. `np.random.seed` seeds the one global generator that `np.random.rand()` and many libraries share; any extra draw by any code moves all later numbers.
*Why not the others:* B: it still works; NumPy keeps it for old code and recommends `Generator`. C: both are pseudo-random, from a formula (PCG64 and the Mersenne Twister). D: seeds can be very large numbers in both.

**6. D.** A graphics card adds many numbers at once, and some operations combine the pieces in whatever order the workers finish. Floating-point addition rounds, so another order gives another last digit: (0.1 + 0.2) + 0.3 is 0.6000000000000001 and 0.1 + (0.2 + 0.3) is 0.6. PyTorch's deterministic mode chooses repeatable ways of computing (or raises an error where none exists), and `cudnn.benchmark = False` stops it from picking the fastest method anew each run.
*Why not the others:* A: a seed does not wear out; the same seed gives the same random numbers every time. B: they store decimals in fp32 and fp16. C: this is normal behavior, described in PyTorch's documentation.

**7. D.** One run of each version is one shuffle each. The seeds alone moved experiment B by a standard deviation of 4.01, from 65 to 80, so a difference of 3 says nothing yet. Run both versions over the same seeds and compare the means; 'Is the difference real?' adds the statistics for how sure you can be.
*Why not the others:* A: 3 orders is well inside the luck of one seed. B: a score above the mean is not worse; and one run says little either way. C: the change did not add randomness; the seeds were already there.

**8. A.** The variance is in the unit squared ("days squared"), which nobody can picture; its square root, the standard deviation, is in days again: "a typical delivery lies about 4 days from the average".
*Why not the others:* B: for a variance below 1, the root is larger (√0.25 = 0.5); the reason is the unit. C: the variance can be computed for any numbers. D: both measure distances from the mean in the same way; neither changes when you add the same number to every value.

**9. B.** They answer two questions: NumPy's default `ddof=0` divides by n (the spread of exactly these numbers), pandas' default `ddof=1` divides by n − 1 (the guess of the spread of the population behind a sample). `np.std(x, ddof=1)` gives pandas' 2.138, `x.std(ddof=0)` NumPy's 2.0.
*Why not the others:* A: both are right for their question. C: NumPy uses every number. D: neither is wrong, and the average of the two means nothing.

**10. B.** The seed sets the first state; every draw computes the next state and moves on, as the toy generator does with `self.state`. Seeding again with 0 starts the same list from the top; drawing without seeding reads further down it.
*Why not the others:* A: the seed is not forgotten: the list it started continues. C: the processor's order of additions does not choose random numbers. D: PyTorch does not mix the clock into a seeded generator.

### Answers: interview questions

#### 1. Two runs of the same training give different scores. Why, and what do you do about it?

- **Why: randomness in training.** Random initial weights; random shuffling of examples each epoch (mini-batch SGD); random train/validation/test splits; random subsampling of rows or features (bagging, random forests); dropout and data augmentation; sampling at temperature above 0 for language models. Plus sources a seed does not control: unseeded libraries, NumPy's global generator shared with other code, hash randomization of strings (set order), multi-threaded reductions and non-deterministic GPU kernels (atomic adds, cuDNN autotuning, cuBLAS with several streams), different library versions or hardware.
- **Make it reproducible.** Seed every generator (Python, NumPy via `default_rng`, scikit-learn `random_state`, `torch.manual_seed`, the DataLoader's workers and generator); prefer one generator per job (`SeedSequence.spawn`); pin library versions and data versions; log seeds and settings with the model (a registry, 'Which model is the real one? A registry'); on a GPU, enable `torch.use_deterministic_algorithms(True)` and `cudnn.benchmark = False` when exact repeats are required. Verify: run twice, same score to the last digit.
- **Measure the variance, do not hide it.** Run several seeds (5 to 30), report the mean, the standard deviation, min and max. On our late-delivery model, varying only the training sample moved the late orders caught in the top 5% by a standard deviation of 4.01 (65 to 80); SGD stopping after 8 to 10 epochs moved it from 63 to 168 (standard deviation 25.6) with nearly identical training loss.
- **Compare honestly.** Same seeds and same splits for both versions (a paired comparison); treat a difference smaller than the seed spread as noise until shown otherwise (confidence intervals, bootstrap, significance tests: 'Is the difference real?'); never pick the best seed by its test score: that is tuning on the test set.
- **Reduce the variance** when it is large: train to convergence, average weights (averaged SGD cut our standard deviation from 25.6 to 1.2), ensembles over seeds, more data, a lower learning rate at the end.

#### 2. What is a random seed, and how does a computer make random numbers?

- A pseudo-random number generator is a deterministic function with a **state**: each call updates the state and returns a number derived from it. The **seed** is the initial state, so it determines the whole sequence. Same seed, same sequence, on any machine with the same algorithm.
- Simplest example, the linear congruential generator: xₖ₊₁ = (a·xₖ + c) mod m. With a = 5, c = 3, m = 16 and seed 7: 6, 1, 8, 11, 10, ..., and the 16th value is 7 again: period 16. Classic constants (Numerical Recipes: a = 1,664,525, c = 1,013,904,223, m = 2³²) give a period of 2³², but the low bits are weak (the lowest alternates) and neighboring seeds give correlated first outputs.
- Real generators: the Mersenne Twister (Python's `random`, NumPy's legacy `RandomState`; period 2¹⁹⁹³⁷ − 1) and PCG64 (NumPy's `default_rng`), with seeds hashed through `SeedSequence` so that nearby seeds give independent streams. `SeedSequence.spawn` (or jumping the state ahead) gives independent parallel streams.
- None of these is cryptographically secure: an observer can predict future outputs. For tokens and passwords, use an OS-backed source (`secrets`, `/dev/urandom`).
- Without a seed, libraries seed from the operating system's entropy, so each run differs.

#### 3. What is the difference between the population variance and the sample variance? Why n − 1?

- Population variance σ² = Σ(xᵢ − μ)² / N, around the true mean μ, for data that is the whole population. Sample variance s² = Σ(xᵢ − x̄)² / (n − 1), the estimate of σ² from a sample.
- Why n − 1: the sample mean x̄ minimizes Σ(xᵢ − c)² over all c, so deviations around x̄ are smaller than around μ; E[Σ(xᵢ − x̄)²] = (n − 1)σ². Dividing by n − 1 makes s² **unbiased** (right on average). Degrees of freedom: given x̄, only n − 1 deviations are free. Our check: 200,000 samples of 3 dice, average 1.9426 with n, 2.9138 with n − 1, truth 35/12 = 2.9167.
- Notes: s (the square root of s²) is still slightly biased low, because the square root is not linear; for large n the difference vanishes. Defaults differ: NumPy `ddof=0`, pandas `ddof=1`, `statistics.variance` uses n − 1 and `pvariance` n, scikit-learn's `StandardScaler` uses `ddof=0`. Always state which one.

#### 4. How do you make a PyTorch training run reproducible, and what can still differ on a GPU?

```python
import os
import random

import numpy as np
import torch

SEED = 56
os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # before CUDA starts; see NVIDIA's cuBLAS docs
random.seed(SEED)  # Python's random
np.random.seed(SEED)  # NumPy's global generator, for libraries that use it
rng = np.random.default_rng(SEED)  # our own NumPy generator, passed explicitly
torch.manual_seed(SEED)  # the processor and every GPU
torch.backends.cudnn.benchmark = False  # do not pick the fastest method anew each run
torch.use_deterministic_algorithms(True)  # deterministic kernels, or an error where none exists


def seed_worker(worker_id: int) -> None:
    """Seed each DataLoader worker process from PyTorch's seed for that worker."""
    worker_seed = torch.initial_seed() % 2**32
    np.random.seed(worker_seed)
    random.seed(worker_seed)


g = torch.Generator()
g.manual_seed(SEED)
# loader = DataLoader(dataset, batch_size=64, shuffle=True, num_workers=4,
#                     worker_init_fn=seed_worker, generator=g)
```

- **What can still differ:** PyTorch's documentation: complete reproducibility is "not guaranteed across PyTorch releases, individual commits, or different platforms", and "may not be reproducible between CPU and GPU executions, even when using identical seeds". Operations without a deterministic implementation raise an error in deterministic mode (in our PyTorch 2.14: `NLLLoss` on CUDA, the backward pass of `AdaptiveAvgPool2d`, and others); you then use `warn_only=True` or another operation. Different GPU models, driver or cuDNN versions, and a different number of GPUs (different reduction order) change results. Deterministic mode can be slower.
- **In practice:** exact repeatability for tests and debugging; for model comparison, several seeds and the spread, because tiny numeric differences can grow over thousands of steps.

#### 5. Write a function that returns the variance of a list of numbers, without NumPy. What can go wrong?

```python
def variance(values: list[float], ddof: int = 0) -> float:
    """Sum of squared deviations from the mean, divided by n - ddof (0: population, 1: sample)."""
    n = len(values)
    if n - ddof <= 0:
        raise ValueError(f"need more than {ddof} numbers, got {n}")
    mean = sum(values) / n  # first pass: the mean
    return sum((x - mean) ** 2 for x in values) / (n - ddof)  # second pass: the squares
```

- **Say which divisor:** `ddof=0` for the whole population, `ddof=1` for a sample (Bessel's correction); a sample of one number has no sample variance.
- **Numerical trap:** the one-pass formula mean(x²) − mean(x)² subtracts two huge, nearly equal numbers. On [1e9 + 4, 1e9 + 7, 1e9 + 13, 1e9 + 16] it gave −128.0 on our server; the right answer is 22.5. The two-pass version subtracts the mean first and keeps its digits. For data that arrives one value at a time and cannot be read twice, Welford's algorithm updates the mean and the sum of squared deviations in one pass, stably ('Statistics on a stream').
- **Edge cases:** an empty list; a generator (it can be read only once: convert to a list first); NaN values (decide: skip or propagate); very long lists (use `math.fsum` for an exactly rounded sum).
- **Check** against `statistics.pvariance` / `statistics.variance` and `np.var(x, ddof=...)`, as our tests do.

### Answers: practice

The three gaps of `gym/056-randomness-you-can-repeat/task.py`:

```python
def mean(values) -> float:
    """The average: the sum of the numbers divided by how many there are."""
    values = np.asarray(values, dtype=np.float64)
    return float(np.sum(values) / values.size)


def variance(values, ddof: int = 0) -> float:
    """The sum of the squared deviations from the mean, divided by n - ddof."""
    values = np.asarray(values, dtype=np.float64)
    n = values.size
    if n - ddof <= 0:
        raise ValueError(f"{n} numbers are too few for ddof={ddof}")
    deviations = values - mean(values)  # how far each number lies from the mean
    return float(np.sum(deviations**2) / (n - ddof))  # squares added, divided by n - ddof


class ToyGenerator:
    ...

    def next_int(self) -> int:
        """Move to the next state with the formula, store it in self.state, and return it."""
        self.state = (self.multiplier * self.state + self.increment) % self.modulus
        return self.state
```

Things to notice:

- `values - mean(values)` subtracts the mean from every number at once (NumPy does the loop), and `deviations**2` squares every deviation. `np.var(values, ddof=ddof)` is the library's version.
- The variance subtracts the mean **before** squaring: the two-pass way, which keeps its digits on large numbers where the shortcut mean(x²) − mean(x)² gave −128.
- `next_int()` must write the new state back to `self.state`. Without that line, every call would compute the same number from the seed, and the "random" list would be one number repeated.
- The finished version, [`src/scratch/numbers/randomness.py`](../../src/scratch/numbers/randomness.py), adds `summarize()` (count, mean, sample standard deviation, smallest, largest), `ToyGenerator.randrange()`, `seed_everything()` and `spawn_generators()`.

<!-- nav:start -->
**Previous:** [055 · Batches, noise and bumpy ground](055-batches-noise-and-bumpy-ground.md) · **Next:** [057 · Drill: tables in place](057-drill-tables-in-place.md) · [Phase 05: Numbers, vectors and gradients](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 36 iterations)
<!-- nav:end -->
