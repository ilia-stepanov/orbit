# 116 · Python that other people can read

`Platform` · `Build` · [Phase 11: Ship the first model](README.md) · 30 minutes

**Goal:** find the "long script" of the late-delivery model honestly (one 51-line `main()` that trains, scores and prints, plus the numbers of the last phase that live only in lab scripts), and move the model's life into small functions with clear names and type hints: one object that holds every choice of a run, a `train()` function, an `evaluate()` function that returns a typed result instead of printing, and a command line that only reads options and prints. Prove that every earlier command still prints the same numbers. Then let the machines check the style and the types, measure what a stricter set of rules would find, and decide what is worth fixing.

**You will learn:** what makes code readable to a stranger (small functions that do one thing, names that say what, one place for each choice, results instead of prints); a settings object as a frozen dataclass, why its list of inputs is a tuple, and why it has no seed; a typed result object with properties; how to cut a long `main()` into pieces without changing what it prints, and how to prove it with `diff`; docstrings, PEP 257 and our own style; type hints beyond the basics: why mypy said "Success" on code it did not really check, missing library stubs, `--strict`, `ArrayLike`, `Any`, `TYPE_CHECKING`, and the real gap it found; the difference between a linter and a formatter, the roughly 400 rules that ruff 0.17 already runs by default, and what a stricter set found (1 finding in our package, 524 in the whole repository); the src layout, modules and packages, `__init__.py`, `python -m`, and what an entry point in `pyproject.toml` would add.

**Words you need first:**

- **Terminal, uv:** the terminal is the text window where you type commands; **uv** is the tool that installs Python and the libraries the project needs, and `uv run ...` runs a command with them ('Setup and first LLM call'). All commands on this page run in the project folder, `~/orbit`.
- **Function, argument, return value:** a **function** is a named piece of code; it takes values in (its **arguments**) and gives one value back (its **return value**).
- **Type hint, mypy:** a **type hint** is a note in the code that says what kind of value belongs in a name, such as `path: Path`; Python does not check it while running. **mypy** is a **type checker**, a tool that reads the code without running it and compares every call with the hints ('Test the pipeline').
- **ruff:** the project's code checker; `uv run ruff check .` is part of the checks of every change. It flags, for example, a list used as a default value (rule B006), but not a copy that is not a copy ('Python traps that interviewers love').
- **Dataclass:** a class (a recipe for objects of one kind) that writes its own setup code from a list of named fields with types; `RunResult` of the orders pipeline is one ('Python traps that interviewers love').
- **The late-delivery model, the exam:** a scikit-learn **pipeline** (fill the missing values with the training medians, put the three inputs on one scale, a logistic regression) trained on the 77,867 orders bought before 1 June 2018 and scored on the **exam**, the 18,603 orders of June to August 2018, 672 of them late ('The first model, end to end'). **Leo's list** is the 930 riskiest exam orders, one in twenty, over the exam's 90 days ('The threshold is a business decision').
- **ROC-AUC, ECE:** ROC-AUC is the chance that a random late order gets a higher probability than a random on-time order (0.5 is a coin; the model scores 0.7343, 'ROC-AUC by hand'); the **ECE** (expected calibration error) measures how far the probabilities are from the real share of late orders (0.0535 on the exam, 'Is 70% really 70%? Calibration').

> **From Kenji, head of the machine learning platform:** Leo's team will build their mornings on the late-delivery model, and soon it needs tests, a record of every training run and a web service. Today, to answer "what exactly was this model trained with, and how good is it?", a new colleague has to read one long function and three lab scripts. Please turn it into code that someone new can read in ten minutes, and let the machines check the style, so that our reviews can talk about the ideas instead of the commas.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read how the model's code was cut into pieces, and what the machines check | 5 min |
| [Practice](#practice) | Prove the numbers did not move, read the new code, run the checkers, watch mypy catch a typo | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'Python traps that interviewers love' and one each from 'Test the pipeline' and 'Generators, decorators and context managers', the Python this page builds on; one from 'The first model, end to end', whose code this page cuts into pieces; three from the phase 'Is the model any good?', whose numbers now move into the product; and two from further back: 'A small pipeline: read, check, write' and 'Randomness you can repeat'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 116` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **type hint** is a note such as `count: int` that says what kind of value belongs in a name; **ruff** is the project's code checker; the **exam** is the 18,603 orders of June to August 2018 that the model never saw while learning.

**1.** *(review: 'Test the pipeline')* A type checker and a test both look for mistakes. Which sentence says what each one proves?

- A. Both run the code; the type checker runs it faster
- B. The type checker reads the code without running it and proves that every call passes the right kinds of values, on every line; a test runs the code and proves that the values are right, on the inputs you chose
- C. The type checker proves the values are right; a test proves the kinds of values are right
- D. A type checker makes tests unnecessary once every function has hints

**Your answer:**

**2.** *(review: 'Python traps that interviewers love')* Four traps sit in the lab scripts of that page. Which one does ruff report?

- A. `clean = raw`, which makes a second name for the same list
- B. `batch.copy()` on a list of lists, which copies only the outer list
- C. Two sorts written in the wrong order, so the last one wins
- D. `def reject(order_id, reason, rejected=[])`, a list as a default value (rule B006)

**Your answer:**

**3.** *(review: 'Generators, decorators and context managers')* The loaders of the late-delivery model open the database with `with connect() as conn:`. What does the `with` statement guarantee?

- A. That the query runs faster
- B. Nothing more than a plain assignment `conn = connect()`
- C. That the object's `__exit__` method runs when the block ends, also when the code inside raises an exception, so the connection is closed in every case
- D. That an exception inside the block is always hidden

**Your answer:**

**4.** *(review: 'Python traps that interviewers love')* Which habit did that page recommend for the steps of a pipeline?

- A. A step returns a new object and leaves the object it was given unchanged, so it can be re-run, tested and reasoned about
- B. A step changes the rows it was given in place, to save memory, and returns nothing
- C. A step makes a `copy.deepcopy` of everything it touches, to be safe
- D. A step changes its input in place and returns it too, so both ways of calling work

**Your answer:**

**5.** *(review: 'The first model, end to end')* `models/delivery/first_model.joblib` holds the trained pipeline. What does that file NOT hold?

- A. The medians that the fill step learned
- B. The weights of the logistic regression
- C. The averages and spreads of the scaling step
- D. Which orders trained it, when, with which code, and what it scored

**Your answer:**

**6.** *(review: 'The threshold is a business decision')* Leo's team can call one order in twenty. What does "930 calls" mean for the exam?

- A. 930 calls a day
- B. 930 calls over the 90 days of the exam, about ten a day: 5% of its 18,603 orders
- C. 930 calls a week
- D. Every late order is called, 672 calls

**Your answer:**

**7.** *(review: 'Is 70% really 70%? Calibration')* The ECE of the late-delivery model is computed on 10 bins that hold the same number of orders, not on bins of equal width (0 to 0.1, 0.1 to 0.2, ...). Why?

- A. Bins of equal width are not allowed by scikit-learn
- B. Bins with the same number of orders always give a smaller ECE, which looks better
- C. The number of bins does not matter for the ECE
- D. The model's probabilities crowd between about 0.03 and 0.2, so bins of equal width put 97% of the exam orders into the first two bins and leave others with one order or none

**Your answer:**

**8.** *(review: 'An honest exam: validation')* Model B added each seller's late share to the model. Five folds of a random split said it was better by +0.036 AUC. What happened on the exam?

- A. B was worse than the model of the phase (AUC 0.7098 against 0.7343): the random split had mixed the months and the sellers, so its best score cheated
- B. B was better by the same +0.036
- C. Both scored exactly the same
- D. B could not be scored on the exam

**Your answer:**

**9.** *(review: 'A small pipeline: read, check, write')* When a file is started with `python -m orbit.pipelines.orders_pipeline`, what is the value of `__name__` inside it, and which trap did that cause?

- A. `"orbit.pipelines.orders_pipeline"`, as always; there was no trap
- B. `"__main__"`, so `logging.getLogger(__name__)` named the logger `__main__`, outside the family `orbit.pipelines`, and its lines never reached the log file
- C. `None`, so the logger had no name
- D. `"orders_pipeline"`, the file name without the folders

**Your answer:**

**10.** *(review: 'Randomness you can repeat')* Why did that page prefer `rng = np.random.default_rng(seed)`, passed to every function that draws, over the old `np.random.seed(seed)`?

- A. The old way is faster
- B. `default_rng` gives truly random numbers that no seed can repeat
- C. The old way seeds one global generator that any library may also draw from, which shifts your numbers; a generator you pass along shows who draws from it
- D. There is no difference; both are the same generator

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How the late-delivery model's code was found, cut into pieces and checked by machines. Every new word is explained the first time it appears. The numbers come from runs on our server (Python 3.12.16, scikit-learn 1.10.0, ruff 0.17.8, mypy 2.5.0) on 27 December 2026; each command is in the practice.

### 1. Find the long script, honestly

A **long script** is code in which one function does everything: loads, computes, decides and prints, in one block from top to bottom. It works, and its author can read it. A stranger cannot answer a simple question without reading all of it.

The late-delivery model had two problems of this kind, and only one of them was visible.

**The visible one.** The function `main()` of `src/orbit/models/delivery/train.py` was 51 lines long and did the eight steps of the model's life ('The first model, end to end'), with the numbers computed in between the `print()` lines. Nothing could get the model's exam numbers without printing them, and nothing could train with another setting without editing the code.

**The hidden one.** The last phase, 'Is the model any good?', taught the model's real report card: ROC-AUC, the cost of Leo's list, the calibration error, an honest validation. Those numbers were computed only inside lab scripts (`labs/095-...`, `labs/099-...`, `labs/100-...`), which are experiments, not product code. The phase also made decisions: Leo's list stays a count of one order in twenty, the seller's late share (model B) was rejected, the plain model stays. None of that was written in the product. And the choices of a run were spread out:

| A reader's question | Where the answer was | Where it is now |
|---|---|---|
| Which inputs? | `FEATURES` in `features.py` | `Settings.features` |
| Which cut date? | `CUT_DATE` in `split.py` | `Settings.cut_date` |
| Which penalty (alpha)? | nowhere: scikit-learn's hidden default, 1.0 | `Settings.alpha` |
| Which threshold? | hidden inside scikit-learn's `predict()` (0.5) | `Settings.threshold` |
| How many calls? | `TOP_SHARE` in `train.py` **and** `CALL_SHARE` in `threshold.py`: two names for one 5% | `Settings.call_share`, one number |
| How many calibration bins? | inside the lab of 'Is 70% really 70%?' | `Settings.calibration_bins` |
| Where is the model saved? | `MODEL_FILE` in `train.py` | `Settings.model_file` |
| AUC, cost, ECE? | three lab scripts | `evaluate()` → `Evaluation` |

Two names for one number is a small bug waiting to happen: a colleague changes Leo's capacity to 6% in one file, and half of the code still uses 5%. (The phase comes back to "one source of truth" for features in 'One feature, two codes: training-serving skew'.)

### 2. What "readable" means

Readable code lets a stranger find an answer by reading a small part. Five habits get you most of the way, the same way a recipe book beats one long paragraph that mixes the shopping list, the cooking and the serving:

1. **Small functions that do one thing**, with a name that says what: `train()`, `evaluate()`, `report_lines()`. If you need "and" to describe a function, it may be two.
2. **Data in, data out.** A function that computes returns a value; it does not print, write files or read the database on the side unless that is its whole job. A value can be tested, printed, saved or sent; a print can only be read by a person.
3. **One place for each choice.** Every number that someone may want to change is named once.
4. **Hints and docstrings** say what goes in and what comes out (parts 6 and 7).
5. **Machines check the boring parts**: a **formatter** fixes the layout, a **linter** flags suspicious code, a type checker compares calls with hints (parts 7 and 8). Reviewers then talk about ideas.

Readable is not the same as short. The new `train.py` is longer than the old one (392 lines against 229) because it has more functions (15 against 8), each with a docstring. What shrank is what a reader must hold in their head at once: the old `main()` was 51 lines, the new one is 5.

### 3. The new layout of the package

A **module** is one Python file; a **package** is a folder of modules with an `__init__.py` file (part 9). The package `orbit.models.delivery` now has three modules for the model's life, each with one job:

```
settings.py   Settings: every choice of a run, in one frozen dataclass; DEFAULTS
evaluate.py   evaluate(labels, probabilities, settings) -> Evaluation: every exam number
train.py      train(settings) -> Trained: load, split, fit
              end_to_end(settings) -> EndToEnd: the eight steps, without printing
              report_lines(result) -> list[str]: the printed lines
              main(argv): the command line: read the options, run, print
```

**Before: the old `main()`**, its steps without the 20 lines of `print()` that followed them:

```python
def main() -> None:
    orders = add_features(load_orders(), load_features())
    train, test = split_by_time(orders)
    model = build_pipeline()
    start = time.perf_counter()
    model.fit(train[FEATURES], train[LABEL])
    fit_seconds = time.perf_counter() - start
    start = time.perf_counter()
    probabilities = late_probability(model, test)
    per_order = (time.perf_counter() - start) / len(test)
    called = pd.Series(model.predict(test[FEATURES]), index=test.index)  # threshold 0.5
    flagged, caught = caught_in_top(test[LABEL], probabilities, TOP_SHARE)
    late = int(test[LABEL].sum())
    size = save_model(model)
    loaded = load_model()
    same = np.allclose(late_probability(loaded, test), probabilities)
    new = made_up_orders()
    new["late probability"] = late_probability(loaded, new)
    one_order = time_one_order(loaded, new.iloc[[0]])
    print(f"trained on {len(train):,} orders in {fit_seconds * 1000:.0f} ms")
    ...  # 19 more lines of print(), with right = round(accuracy(...) * len(test)) inside
```

**After: the new `main()`**, and the function it calls:

```python
def main(argv: Sequence[str] | None = None) -> None:
    """The command: read the options, run the life of the model, print the report."""
    args = parse_args(argv)
    result = end_to_end(settings_from_args(args))
    print("\n".join(report_lines(result, metrics=args.metrics)))


def end_to_end(settings: Settings = DEFAULTS, orders: pd.DataFrame | None = None) -> EndToEnd:
    trained = train(settings, orders)
    test, features = trained.test, settings.features
    start = time.perf_counter()
    probabilities = late_probability(trained.model, test, features)
    seconds_per_order = (time.perf_counter() - start) / len(test)
    evaluation = evaluate(test[LABEL], probabilities, settings)
    size = save_model(trained.model, settings.model_file)
    loaded = load_model(settings.model_file)
    same = bool(np.allclose(late_probability(loaded, test, features), probabilities))
    new = made_up_orders()
    new["late probability"] = late_probability(loaded, new, features)
    one_order = time_one_order(loaded, new.iloc[[0]])
    return EndToEnd(trained, evaluation, seconds_per_order, size, same, new, one_order)
```

What changed: each choice comes from `settings`; the numbers come back as an `EndToEnd` object instead of being printed; `orders` can be passed in, so a test can run the whole life on forty made-up orders without a database; and `main()` only reads options and prints.

**Keeping every earlier command working.** Pages 020 to 105 run commands such as `uv run python -m orbit.models.delivery.train` and import names such as `build_pipeline`, `late_probability`, `caught_in_top`, `load_model`, `made_up_orders`, `time_one_order`, `TOP_SHARE` and `MODEL_FILE`. A refactoring (changing how code is written without changing what it does) must not break them. So every old name still exists: new arguments have defaults that give the old behavior (`build_pipeline(alpha=1.0)`, `late_probability(model, orders, features=FEATURES)`), and `TOP_SHARE` and `MODEL_FILE` stay importable from `train.py`. We ran the command before and after and compared the outputs with `diff` (a tool that prints the lines in which two files differ): only two lines differed, the two timings (training took 162 ms in one run and 112 ms in the other; one prediction 2.13 ms and 2.37 ms). Every count, share and probability was the same. The eleven lab scripts of pages 056 to 105 that use the model ran again and printed the lines of their results files, timings aside; the 68 old tests of the package still pass.

### 4. One object for every choice: a frozen dataclass

`Settings` in `settings.py` holds every choice of a run:

```python
@dataclass(frozen=True)
class Settings:
    features: tuple[str, ...] = tuple(FEATURES)
    cut_date: pd.Timestamp = CUT_DATE
    alpha: float = 1.0
    threshold: float = 0.5
    call_share: float = CALL_SHARE
    calibration_bins: int = 10
    model_file: Path = MODEL_FILE

    def __post_init__(self) -> None:
        if self.alpha < 0:
            raise ValueError(f"alpha must be 0 or more, got {self.alpha}")
        ...  # one check per field
```

Each line is a **field**: a name, a type hint, a default. The defaults are the model of the course, so `Settings()` gives the numbers of the earlier pages, and `Settings(alpha=10.0)` is "the same, with a stronger penalty". Five decisions are hidden in these lines:

- **Frozen.** `frozen=True` makes every object refuse changes after it is made: `settings.alpha = 3.0` raised `FrozenInstanceError: cannot assign to field 'alpha'`. A run cannot change its own settings halfway through, and a function cannot change them behind its caller's back (the aliasing trap of 'Python traps that interviewers love'). To change one, make a new one: `dataclasses.replace(settings, alpha=10.0)`.
- **A tuple, not a list.** `features` is a tuple (a sequence that cannot change). A list could be changed from outside even in a frozen object, because frozen stops only the replacing of a field, not changes inside it. And a dataclass refuses a list as a default anyway, as 'Python traps that interviewers love' showed (`ValueError: mutable default ... use default_factory`).
- **Checks at the door.** `__post_init__` is a method a dataclass calls right after it has filled the fields. Ours refuses a negative alpha, a threshold outside 0 to 1, a share of calls of 0, an empty list of inputs. `Settings(alpha="10")` raised `TypeError: '<' not supported between instances of 'str' and 'int'` at once; without the check, `build_pipeline(alpha="strong")` built a model without complaint, and the error came only at `fit()`, from deep inside scikit-learn.
- **No seed, on purpose.** Nothing in this model is random: the split is by date, and the solver of scikit-learn's logistic regression gives the same answer on every run. A setting that changes nothing would mislead a reader into thinking it matters. (Passing `random_state=0` would even change the model file by one byte, and the printed size with it.) A model with a random part, such as the trees of a later phase, adds a seed.
- **One default object.** `DEFAULTS = Settings()` is made once at the bottom of `settings.py`, and functions use it as their default value: `def train(settings: Settings = DEFAULTS, ...)`. Part 8 tells why the obvious `settings: Settings = Settings()` made ruff complain.

**Why not a dict?** `{"alpha": 1.0}` has no types, accepts any key (a typo such as `"aplha"` is silently a new setting), and can be changed by anyone holding it. A `NamedTuple` (a tuple with named fields, as `OperatingPoint` of `threshold.py`) is frozen too but cannot check its values. Libraries such as pydantic (which checks values against their types while the program runs; FastAPI uses it) can also read settings from environment variables. For a training run, a frozen dataclass is the smallest tool that does the job.

### 5. Return a typed result, print at the edge

`evaluate()` in `evaluate.py` takes the labels (1 = late) and the model's probabilities and returns an `Evaluation`, a frozen dataclass with one field per number:

```python
@dataclass(frozen=True)
class Evaluation:
    orders: int  # 18,603
    late: int  # 672
    threshold: float  # 0.5
    called: int  # orders above the threshold
    caught: int  # of those, really late
    right: int  # calls that matched the label
    flagged: int  # the length of Leo's list (930)
    caught_in_top: int  # late orders on it (76)
    cost_of_list: float  # R$ 53,470 with the prices of 'The threshold is a business decision'
    cost_of_nobody: float  # R$ 53,760
    auc: float  # 0.734282
    mean_probability: float  # 0.0896
    calibration_error: float  # 0.0535
    brier: float  # 0.03729

    @property
    def saving(self) -> float:
        return self.cost_of_nobody - self.cost_of_list  # R$ 290
```

A **property** (the `@property` line) is a method that is read like a field: `result.saving`, without brackets. It is computed from the other fields, so it can never disagree with them.

The numbers are the ones the last phase measured, now in one place. Two formulas, read out loud:

> AUC = the share of (late order, on-time order) pairs in which the late order got the higher probability (ties count one half)

On the exam: 672 late × 17,931 on-time orders = 12,049,632 pairs, of which the late order wins 8,847,822: 8,847,822 ÷ 12,049,632 = 0.734282 ('ROC-AUC by hand').

> ECE = Σ over the bins b of (n_b ÷ n) × |late_b − p_b|

Read it as "for each bin, take the share of all orders that fall into it (n_b ÷ n) times the distance between the share of late orders in the bin (late_b) and the mean probability in the bin (p_b); add them up". The docstring of `calibration_error()` works it for ten orders in two bins of five: bin 1 has mean probability 0.1 and 1 late order (share 0.2), bin 2 has mean 0.5 and 3 late (share 0.6), so ECE = 0.5 × |0.2 − 0.1| + 0.5 × |0.6 − 0.5| = 0.05 + 0.05 = 0.1. On the exam, 10 bins of about 1,860 orders each give 0.0535. Our `calibration_error()` gives exactly what the hand-written version in `src/scratch/metrics/calibration.py` gives; a test compares them on 24 cases.

**Why return, not print.** The tests check the fields directly, on made-up data. The next pages of this phase will want the same numbers to record a training run and to answer a request, and they will read fields, not parse printed text. And the decision of what to show belongs to whoever shows it: `report_lines()` turns an `EndToEnd` into exactly the lines the earlier pages print, and `--metrics` adds three more.

**The command line** (CLI, command-line interface: the options a program takes when it is started from the terminal) uses Python's module **argparse**, which reads the words typed after the command, checks them and writes the `--help` text. `main(argv=None)` takes the words as an argument: `None` means "the words typed in the terminal", and a test can pass `["--alpha", "10"]` instead. `--alpha strong` stopped with `argument --alpha: invalid float value: 'strong'` before anything was loaded.

### 6. Docstrings: the contract of a function

A **docstring** is a text in quotes on the first line of a module, a class or a function. PEP 257 (PEP: Python Enhancement Proposal, a numbered document that sets a rule for the language) defines it: "A docstring is a string literal that occurs as the first statement in a module, function, class, or method definition." Python keeps it: `help(evaluate)` prints it, and editors show it when you hover over a call. A **comment** (`# ...`) explains a line to someone reading the code; a docstring explains the function to someone calling it.

PEP 257 says a function's docstring "should summarize its behavior and document its arguments, return value(s), side effects, exceptions raised". Our project's style, from Rule 4 of the course, writes that as **In** and **Out** with one worked example, as in `calibration_error()` above. Other common styles are Google's (`Args:`, `Returns:`) and NumPy's (`Parameters`, `Returns` under dashed lines); a team picks one and keeps it.

A good docstring says what a reader cannot see in the code: what the numbers mean (`call_share`: "one in twenty"), the rule at the edge ("above the threshold, not at or above"), what is NOT done ("Nothing is printed"), and why a strange choice was made ("no seed here on purpose"). It does not repeat the code line by line.

### 7. Type hints: what a checker does with them

'Test the pipeline' showed the basics: Python ignores hints while running, and mypy compares calls with them. Four things matter on real code.

**Hints are what mypy checks; without them it checks little.** mypy does not look inside a function without hints. Our test: `def share(late, orders): return late / orders + "%"` passed with no error; the same body with `late: int, orders: int) -> float` was flagged, `Unsupported operand types for + ("float" and "str")`. This is **gradual typing**: you can add hints one function at a time, and mypy checks what is hinted. mypy's guide calls passing `mypy --strict` "an excellent goal to aim for".

**Libraries without hints.** Plain `uv run --with mypy mypy src/orbit/models/delivery` on the old package gave 11 errors, none of them about our code: `Library stubs not installed for "pandas"` and `module is installed, but missing library stubs or py.typed marker` for scikit-learn and joblib. A **stub** is a file of hints for a library written without them (pandas' stubs are a separate package, pandas-stubs); a **py.typed** file inside a package says "my hints are meant to be checked" (PEP 561). scikit-learn and joblib ship neither, so mypy can only treat their objects as `Any` (the hint that means "any kind; do not check"). With `--ignore-missing-imports` (treat such libraries as `Any` instead of failing), the old package gave `Success: no issues found in 8 source files`, and with pandas-stubs added for one run, also Success. That "Success" meant less than it says: functions without hints were not looked into, and every pandas or scikit-learn value was `Any`.

**`--strict` asks for hints everywhere.** On the old package `mypy --ignore-missing-imports --strict` found 14 problems in 5 files: functions without hints (`load_orders(conn=None)`, `distance_km(lat1, lng1, lat2, lng2)`, the `y_true, scores` of four functions in `threshold.py`), a bare `tuple` without saying of what, a function that returned `Any` while promising a NumPy array, and calls from hinted code into unhinted code. We added the hints (and no other change of behavior) and it went to 2, both calls to `connect()` in `src/orbit/data/shop_db.py`, which belongs to another part of the project; with `--untyped-calls-exclude orbit.data.shop_db` (do not complain about calls into that module) it says Success on all 10 files. Three tools of hinting appeared on the way:

- `ArrayLike` (from `numpy.typing`) means "anything NumPy can turn into an array": a list, an array, a pandas column. `threshold.py` and `evaluate.py` take labels and scores this way.
- `Any`, written on purpose, when the truth cannot be said in one type: `distance_km()` returns a number for numbers and a pandas column for columns. Its docstring says so.
- `if TYPE_CHECKING:` (from `typing`) is a block that only type checkers read, never the running program. The loaders import psycopg's `Connection` type there, so that `conn: "Connection[Any] | None"` can be checked without loading the database library when the module is imported (the hint is in quotes because the name does not exist while the program runs).

**The one real gap it found.** With hints on `conn`, mypy saw that psycopg's `cursor.description` (the list of the columns of an answer) is `None` for a statement that returns no rows, and that `[column.name for column in cursor.description]` would then fail with `'NoneType' object is not iterable`. Our queries are all SELECTs, so it never happened; but a colleague who passes the wrong SQL now gets `ValueError: the query returned no columns` instead of a puzzle. This is the typical find of a type checker on code that already works: not a crash today, a confusing crash tomorrow.

**What it caught in a typo test** (practice step 4): reading `result.acu` instead of `result.auc`, `Settings(alpha="10")`, `build_pipeline(alpha="strong")` and `settings.alpha = 3.0` on a frozen object: four lines, four errors, before anything ran. Running Python on the same lines finds them one at a time, and the third one only when `fit()` is reached.

How long: mypy took 4.2 to 4.6 s on the package the first time (3 runs) and 0.21 to 0.23 s when its cache was warm (it keeps results of unchanged files in `.mypy_cache/`, which holds its own `.gitignore`, so git ignores it). We did not add mypy to the project: `uv run --with mypy` downloads it for one run.

### 8. A linter, a formatter, and how strict to be

A **formatter** rewrites the layout of the code (spaces, line breaks, quotes) without changing what it does: `uv run ruff format` turns any layout into the same one, so nobody argues about commas in a review. A **linter** reads the code and flags lines that break a rule: a likely bug, a forgotten import, a dangerous habit; some of its findings it can fix itself (`--fix`). ruff is both: `ruff format` is the formatter, `ruff check` the linter. Our `pyproject.toml` sets only `line-length = 100`.

**What ruff already checks.** Older versions of ruff ran a few dozen rules by default. Version 0.17.8, ours, runs 407 rules when nothing is selected (`uv run ruff check --show-settings` lists them; the documentation page *Default rules* starts "Ruff enables the following rules by default:"): sorted imports (I001), modern syntax for our Python version (42 UP rules), most of the bugbear rules (B, such as B006 and B008), and many more. `uv run ruff check .` passed on the whole repository before this page, so the code already met all of them.

**A stricter set.** We added E, F, I, B, UP, SIM and N on top of the default (`--extend-select E,F,I,B,UP,SIM,N`: all of pycodestyle's E rules, all of bugbear, simplifications, naming). On the old package it found **one** problem: a line of 102 characters (E501, line too long; the formatter cannot split a long text). On the new code it found ten more while we wrote it, all fixed:

- **B008, three times**: `def train(settings: Settings = Settings())` calls a function in a default value, which Python runs once, when the `def` line runs ('Python traps that interviewers love'). For a frozen object that is harmless, and ruff knows it: in a test file that defined the frozen class and the function together, ruff said nothing. But ruff reads one file at a time, and in `train.py` it could not see that `Settings` is frozen. The fix it suggests, a module-level object, is `DEFAULTS`.
- **ISC004, seven times**: two texts written next to each other inside a list, `["a" "b", "c"]`, are glued into one item, `"ab"`. Often that is a forgotten comma. Ours were on purpose (a long line of the report split in two), and we rewrote them so that no reader has to wonder.

**Even stricter families**, on the old package, and what we did:

| Rules | Found | What they want | Worth it for us? |
|---|---|---|---|
| ANN (annotations) | 16 | a hint on every argument | yes: we added them (part 7) |
| D (pydocstyle) | 23 | mostly D401, "first line in the imperative mood" (PEP 257: "Return that", not "The model's probability") | no: our "In/Out" style is a choice; two missing docstrings were for `main()` |
| RUF | 14 | 13 × RUF002, "ambiguous character in a docstring": the × and − signs of our formulas | no: they are on purpose (Rule 1) |
| EM, TRY | 9 + 9 | no message text written directly inside `raise ValueError(...)` | no: the message is where a reader looks for it |

**The whole repository?** The same stricter set on the whole repository, as it was before this page (335 Python files), found **524** problems: 361 lines too long (E501, 256 of them in lab scripts), 81 `zip()` without `strict=` (B905), 34 imports not at the top of the file (E402, mostly lab scripts that set things up first), 16 loop variables that are not used (B007), 26 names against PEP 8's naming rules (N, such as a matrix called `X`), and 6 others. Almost all of them are in labs and tests that written pages show and explain; changing 524 lines would change code that the pages quote, for little gain. **We did not turn the stricter set on in `pyproject.toml`**: the default already contains the rules that catch bugs (I, UP, most of B), and the package itself passes the stricter set. If one rule deserves a cleanup of its own later, it is B905: `zip(a, b)` silently stops at the shorter list, and `zip(a, b, strict=True)` raises an error when the lengths differ.

How long: `ruff check` on the 335 files took 0.05 to 0.06 s, starting the tool included (5 runs, no cache), and `ruff format --check` 0.06 to 0.07 s on 621 files (the formatter also formats the code blocks inside our Markdown pages). That is why it runs before every change: it costs nothing.

### 9. Project layout: modules, packages, src, `python -m`

A **project layout** is the way the folders and files of a project are arranged, so that people and tools find things. Ours is the **src layout**: the code that gets installed lives under `src/`, in two packages, `src/orbit/` (the product) and `src/scratch/` (the models written by hand); tests, labs and scripts live outside it.

- A **module** is one `.py` file: `src/orbit/models/delivery/train.py` is the module `orbit.models.delivery.train`.
- A **package** is a folder of modules with an `__init__.py` file, which Python runs when the package is first imported. Ours hold only a docstring (the list of the package's modules and the pages that made them). A folder without `__init__.py` is still importable as a "namespace package" (PEP 420), a feature for splitting one package across several folders; it hides mistakes, so every folder of ours has one.
- **Why src.** `pyproject.toml` (the file that describes the project) tells the build tool, hatchling, that `src/scratch` and `src/orbit` are the packages. `uv sync` installs the project in **editable** mode: it puts a small file `_editable_impl_orbit.pth` into the environment (`.venv/`), which holds the path of `~/orbit/src`, so `import orbit` works from any folder and always reads the current code. Because `src/` is not the project folder, Python cannot import the package "by accident" from wherever you started it: tests and tools see the same installed package that a user would.
- **`python -m`.** `uv run python -m orbit.models.delivery.train` runs a module by its import name, inside its package, from any folder. Python sets that module's `__name__` to `"__main__"`, which is why the file ends with `if __name__ == "__main__": main()`: run as a program, it calls `main()`; imported by a test or a lab, it does nothing. A package itself cannot be run without a `__main__.py` file: `python -m orbit.models.delivery` said `'orbit.models.delivery' is a package and cannot be directly executed`.
- **Entry points.** `pyproject.toml` can declare commands: `[project.scripts]` with a line `orbit-train = "orbit.models.delivery.train:main"` would make `uv sync` write a small program `orbit-train` into `.venv/bin/`, which calls `main()` with no arguments; argparse then reads the words typed after it, so `uv run orbit-train --metrics` would work. We did not add one: every page uses the `python -m` command, and a second name for the same thing would be one more thing to explain. `main(argv=None)` is already written the way an entry point calls it, so adding one later is a one-line change.

### Key terms

| Term | Meaning |
|---|---|
| **Module** | One Python file; `train.py` in `src/orbit/models/delivery/` is the module `orbit.models.delivery.train` |
| **Package** | A folder of modules with an `__init__.py` file, imported by its dotted name: `orbit.models.delivery` |
| **Type hint** | A note after a name, such as `alpha: float` or `-> Evaluation`, that says what kind of value belongs there; Python ignores it while running, type checkers read it |
| **Docstring** | The text in quotes on the first line of a module, class or function; `help()` prints it; it says what goes in, what comes out and why |
| **Linter** | A tool that reads code and flags lines that break a rule (a likely bug, an unused import, a risky habit); ruff's `check` |
| **Formatter** | A tool that rewrites the layout of code (spaces, line breaks, quotes) into one fixed style without changing what it does; ruff's `format` |
| **Project layout** | How the folders and files of a project are arranged so that people and tools find things; ours is the src layout |
| **src layout** | A layout in which the installed code lives under `src/`, so it is never imported by accident from the project folder |
| **Long script** | Code in which one function loads, computes, decides and prints in one block |
| **Refactoring** | Changing how code is written without changing what it does, proved by tests or by comparing outputs |
| **Settings object** | One object that holds every choice of a run; here a frozen dataclass, `Settings` |
| **Frozen dataclass** | A dataclass whose objects refuse any change after they are made; "changing" one makes a new one |
| **Property** | A method read like a field, without brackets (`result.saving`), computed from the other fields |
| **Gradual typing** | Adding hints one function at a time; the type checker checks what is hinted |
| **Stub** | A file of type hints for a library that ships none, such as pandas-stubs |
| **`Any`** | The hint that means "any kind of value; do not check it" |
| **Entry point** | A command declared in `pyproject.toml` (`[project.scripts]`) that calls a Python function, installed into `.venv/bin/` |
| **CLI** | Command-line interface: the options a program takes when started from the terminal, read here by argparse |

### Common mistakes

- A function that computes and prints. Return the numbers; print them at the edge, in `main()`.
- The same choice written in two places (`TOP_SHARE` and `CALL_SHARE`). Name each number once and import it.
- A settings dict that anyone can change, with keys that are never checked. Use a frozen dataclass with types and a `__post_init__` check.
- A list inside a "frozen" object: frozen stops replacing the field, not changing the list. Use a tuple.
- A setting that does nothing (a seed for a model with no randomness). It makes readers believe it matters.
- `settings: Settings = Settings()` as a default in another module: safe only because `Settings` is frozen, and ruff cannot see that from there. Use one module-level `DEFAULTS`.
- Believing "mypy: Success" on code without hints. mypy does not look inside unhinted functions, and library objects without stubs are `Any`. Try `--strict` to see what is not checked.
- `--ignore-missing-imports` for the whole project forever. It is a choice to check less; mypy's guide warns it "can hide errors later on".
- Turning on every linter rule at once on an old code base. Measure the counts per rule first, keep what catches bugs, and fix in small steps.
- Arguing about layout in a code review. Let the formatter decide.
- A refactoring without a check that the output is the same. Run the command before and after and `diff` the outputs.
- Renaming or removing a function that other code imports. Keep the old name, or move it with a thin alias, and grep the repository for every user first.
- `python path/to/file.py` instead of `python -m package.module`: it works for our files only because they use full imports such as `from orbit.models.delivery.data import ...`; a file with relative imports (`from .data import ...`) fails when run by its path.

### Read more

- PEP 8, [*Style Guide for Python Code*](https://peps.python.org/pep-0008/): names, layout, and "A Foolish Consistency is the Hobgoblin of Little Minds".
- PEP 257, [*Docstring Conventions*](https://peps.python.org/pep-0257/): the definition quoted in part 6 and the one-line and many-line forms.
- Python documentation, [*dataclasses*](https://docs.python.org/3/library/dataclasses.html): `frozen`, `__post_init__`, `replace()`, and why a list default is refused.
- mypy documentation, [*Using mypy with an existing codebase*](https://mypy.readthedocs.io/en/stable/existing_code.html): gradual typing, missing stubs, and `--strict` as the goal.
- PEP 561, [*Distributing and Packaging Type Information*](https://peps.python.org/pep-0561/): stubs and the `py.typed` marker.
- ruff documentation, [*Default rules*](https://docs.astral.sh/ruff/default-rules/) and [*The Ruff Formatter*](https://docs.astral.sh/ruff/formatter/).
- Python Packaging User Guide, [*src layout vs flat layout*](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/) and [*Writing your pyproject.toml*](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/) (its part on creating executable scripts is `[project.scripts]`).

## Practice

Everything runs in the **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. The first command reads the shop's database (PostgreSQL, in the container `orbit-postgres`; only reads, nothing is written); the others need no database. No graphics card.

### 1. The same numbers before and after (2 min)

Run the model's command, as 'The first model, end to end' did (it trains, scores, saves `models/delivery/first_model.joblib`, loads it and predicts two made-up orders, in about 3 seconds):

```bash
uv run python -m orbit.models.delivery.train --metrics
```

What we got (the first lines are exactly what the earlier pages show, the timings aside; `--metrics` adds the last three):

```text
trained on 77,867 orders in 81 ms
exam: 18,603 orders, 672 late (3.61%)
accuracy at threshold 0.5: 17,932 of 18,603 right (96.39%); baseline 'always on time': 17,931 (96.39%)
called late: 3, of them really late: 2
riskiest 5% (930 orders): 76 of 672 late orders  (random pick of 930: about 33.6)
average probability on the exam: 8.96%
model file: models/delivery/first_model.joblib, 2,042 bytes; loaded, same answers: True
prediction time: 0.18 µs per order in a batch, 2.03 ms for one order alone (median of 100)
             distance_km  weight_kg  promised_days  late probability
to Recife       2130.403        2.5           15.0             0.320
to Campinas       83.635        2.5           15.0             0.077
ROC-AUC on the exam: 0.734282
Leo's list costs R$ 53,470, calling nobody R$ 53,760: saving R$ 290
calibration: ECE 0.0535 (10 bins of equal size), Brier score 0.03729
```

The last three lines are the numbers of the phase 'Is the model any good?' (AUC, the saving of Leo's list with the prices agreed with Leo and Sam, the calibration error), now computed by product code. Then see the options the command takes (**argparse**, Python's module for command-line options, wrote this text from the code):

```bash
uv run python -m orbit.models.delivery.train --help
```

It lists `--alpha`, `--cut-date`, `--model-file` and `--metrics`. To try a stronger penalty without overwriting the model of the course: `uv run python -m orbit.models.delivery.train --alpha 10 --model-file /tmp/strong.joblib`.

### 2. Read the new code (2 min)

Open the three modules and read only the docstrings at the top and the function names:

- [`src/orbit/models/delivery/settings.py`](../../src/orbit/models/delivery/settings.py): `Settings` and `DEFAULTS`. Which field would you change to give Leo's team 6% of the orders?
- [`src/orbit/models/delivery/evaluate.py`](../../src/orbit/models/delivery/evaluate.py): `calibration_error()`, `Evaluation`, `evaluate()`.
- [`src/orbit/models/delivery/train.py`](../../src/orbit/models/delivery/train.py): read `main()` (5 lines) and `end_to_end()`, then compare with theory part 3.

Or ask Python for a docstring, as a colleague would:

```bash
uv run python -c "from orbit.models.delivery.evaluate import evaluate; help(evaluate)"
```

(`python -c "..."` runs the Python code in quotes; `help()` prints the docstring and the hints; press `q` to leave.)

### 3. Let the machines check (3 min)

The **linter** with the project's rules, then with the stricter set of theory part 8, then the **formatter** in check mode (it says what it would change and changes nothing):

```bash
uv run ruff check src/orbit/models/delivery
uv run ruff check --extend-select E,F,I,B,UP,SIM,N --statistics src/orbit/models/delivery
uv run ruff format --check src/orbit/models/delivery
```

All three should pass (`All checks passed!` and `10 files already formatted`). Now the even stricter families, to see what we chose not to follow (`--statistics` prints one line per rule with its count):

```bash
uv run ruff check --extend-select D,RUF,EM,TRY --statistics src/orbit/models/delivery
```

Then the **type checker**, mypy, downloaded for one run (it is not part of the project), first plain, then strict:

```bash
uv run --with mypy mypy src/orbit/models/delivery
uv run --with mypy mypy --ignore-missing-imports --strict --untyped-calls-exclude orbit.data.shop_db src/orbit/models/delivery
```

The first one fails with 13 errors, all `import-untyped`: the libraries pandas, scikit-learn and joblib ship no hints (theory part 7). The second says `Success: no issues found in 10 source files`. Drop `--untyped-calls-exclude orbit.data.shop_db` to see the two calls into the unhinted `connect()`.

### 4. Watch mypy catch a typo (2 min)

Save these lines as `/tmp/typo.py` (a file outside the project, so nothing in the repository changes):

```python
import numpy as np

from orbit.models.delivery.evaluate import evaluate
from orbit.models.delivery.settings import Settings
from orbit.models.delivery.train import build_pipeline

result = evaluate(np.array([1, 0, 0]), np.array([0.9, 0.2, 0.1]))
print(result.acu)
settings = Settings(alpha="10")
build_pipeline(alpha="strong")
settings.alpha = 3.0
```

and check it:

```bash
MYPYPATH=src uv run --with mypy mypy --ignore-missing-imports /tmp/typo.py
```

(`MYPYPATH=src` tells mypy where to find our packages' source: our installed package has no `py.typed` marker, so without it mypy would skip our hints as it skips scikit-learn's.) What we got:

```text
/tmp/typo.py:8: error: "Evaluation" has no attribute "acu"  [attr-defined]
/tmp/typo.py:9: error: Argument "alpha" to "Settings" has incompatible type "str"; expected "float"  [arg-type]
/tmp/typo.py:10: error: Argument "alpha" to "build_pipeline" has incompatible type "str"; expected "float"  [arg-type]
/tmp/typo.py:11: error: Property "alpha" defined in "Settings" is read-only  [misc]
Found 4 errors in 1 file (checked 1 source file)
```

Four mistakes, found before anything ran. Now run it with Python (`uv run python /tmp/typo.py`): it stops at the first one, `AttributeError: 'Evaluation' object has no attribute 'acu'`, and you would have to fix and rerun three more times. Delete the file afterwards: `rm /tmp/typo.py`.

### 5. Run the tests of the package (1 min)

```bash
uv run pytest -q tests/test_delivery_*.py
```

We got `112 passed`: the 68 old tests of the package unchanged, and 44 new ones in [`tests/test_delivery_evaluate.py`](../../tests/test_delivery_evaluate.py) (the settings refuse bad values, `calibration_error()` equals the hand-written one, `evaluate()` agrees with scikit-learn, `caught_in_top()` and `threshold.py`) and [`tests/test_delivery_train_cli.py`](../../tests/test_delivery_train_cli.py) (train and the whole life on forty made-up orders, the shape of the report, the options). None needs the database: `train()` and `end_to_end()` take the orders as an argument, and `main()` is tested with pytest's `monkeypatch` (a fixture that replaces a name for one test, here `load_examples`). The tests that check a trained model's behavior come in the next page, 'Tests for machine learning code'.

### What you built

- [`src/orbit/models/delivery/settings.py`](../../src/orbit/models/delivery/settings.py): `Settings`, every choice of a training run in one frozen dataclass that checks itself, and `DEFAULTS`.
- [`src/orbit/models/delivery/evaluate.py`](../../src/orbit/models/delivery/evaluate.py): `evaluate()` → `Evaluation` (accuracy, Leo's list and its cost, ROC-AUC, ECE, Brier), and `calibration_error()`.
- [`src/orbit/models/delivery/train.py`](../../src/orbit/models/delivery/train.py) cut into `train()`, `end_to_end()`, `report_lines()`, `parse_args()`, `settings_from_args()` and a five-line `main()`, with the options `--alpha`, `--cut-date`, `--model-file` and `--metrics`; every old name and every old printed number kept.
- Type hints on every function of the package (`threshold.py`, `data.py`, `features.py`, `duration.py`): `mypy --strict` went from 14 problems to 0 (with calls into `shop_db.py` excluded), and the loaders now say clearly when a query returns no columns.
- 44 new tests, and a measured answer for Kenji: the package passes ruff's default 407 rules and a stricter set; the whole repository would have 524 findings under that set, mostly long lines in lab scripts, so the project keeps its rules as they are.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

A few words used below: a **dataclass** is a class that writes its own setup code from a list of fields; **ruff** is the project's linter (it flags lines that break a rule) and formatter (it rewrites the layout); **mypy** is a type checker (it compares calls with the type hints without running the code).

**1.** The model's command was run before and after the code was cut into functions, and the two outputs were compared with `diff`. What differed?

- A. The number of late orders on Leo's list
- B. Only the two timing lines (how long training and one prediction took); every count, share and probability was the same
- C. Nothing at all, not even the timings
- D. The size of the model file

**Your answer:**

**2.** Why is `Settings` a **frozen** dataclass?

- A. Frozen objects are faster to train with
- B. Python requires it for every dataclass with defaults
- C. A run cannot change its own settings halfway, no function can change them behind its caller's back, and one shared default object is safe; to "change" one you make a new one with `dataclasses.replace()`
- D. So that it can be written to a file

**Your answer:**

**3.** Why is `Settings.features` a tuple, not a list?

- A. A list inside a frozen object can still be changed from outside, and a dataclass refuses a list as a default value anyway; a tuple cannot change
- B. scikit-learn reads only tuples
- C. Tuples print more nicely
- D. There is no reason; a list would be the same

**Your answer:**

**4.** ruff's rule B008 (a function call in a default value) flagged `def train(settings: Settings = Settings())` in `train.py`, but not the same line in a small file that also defined `Settings`. Why?

- A. B008 is switched off for small files
- B. The call is dangerous only in `train.py`
- C. ruff checks a file only the second time
- D. ruff reads one file at a time: in the small file it could see that `Settings` is frozen and therefore harmless as a default; in `train.py` the class comes from another module, so it could not. The fix is one module-level object, `DEFAULTS`

**Your answer:**

**5.** On the old package, `mypy --ignore-missing-imports` said `Success: no issues found`. What did that mean?

- A. The code had no mistakes of any kind
- B. mypy had checked every line against scikit-learn's hints
- C. The tests were no longer needed
- D. Less than it says: mypy does not look inside functions without hints, and the objects of libraries without stubs became `Any`; with `--strict` it found 14 problems

**Your answer:**

**6.** What did mypy find, once `conn` had a hint, that changed the code?

- A. A wrong number in the exam
- B. psycopg's `cursor.description` is `None` for a statement that returns no rows, so the list of column names would fail with an unclear error; the loaders now raise `ValueError: the query returned no columns`
- C. That pandas cannot read dates
- D. That `load_orders()` wrote to the database

**Your answer:**

**7.** Which sentence describes a formatter and a linter?

- A. Both only change the code's layout
- B. A linter runs the tests; a formatter runs the type checker
- C. A formatter rewrites the layout (spaces, line breaks, quotes) without changing what the code does; a linter flags lines that break a rule, such as a likely bug, and can fix some of them
- D. A formatter finds bugs; a linter makes the code shorter

**Your answer:**

**8.** Why did we NOT turn the stricter rule set (E, F, I, B, UP, SIM, N) on in `pyproject.toml` for the whole repository?

- A. It found 524 problems, mostly lines too long (361) and `zip()` without `strict=` (81) in lab scripts and tests that written pages show; ruff's default of 407 rules already holds the rules that catch bugs, and our package passes the stricter set anyway
- B. ruff cannot read `pyproject.toml`
- C. The stricter set found nothing
- D. Stricter rules make the code slower

**Your answer:**

**9.** What happened with `uv run python -m orbit.models.delivery`, without `.train`?

- A. An error: a package cannot be run as a program unless it has a `__main__.py` file; `python -m` runs a module by its import name
- B. It trained the model, as `.train` does
- C. It ran every module of the package one after another
- D. It printed the package's docstring

**Your answer:**

**10.** What would the line `orbit-train = "orbit.models.delivery.train:main"` under `[project.scripts]` in `pyproject.toml` do?

- A. Run `main()` every night
- B. Rename the module `train.py`
- C. After `uv sync`, put a small program `orbit-train` into `.venv/bin/` that calls `main()` with no arguments, so argparse reads the words typed after it and `uv run orbit-train --metrics` works; we did not add it, because every page uses `python -m`
- D. Install the model on a server

**Your answer:**

## Interview questions

Answer each one out loud, as in an interview, then compare with the model answers in [Answers: interview questions](#answers-interview-questions). A **type hint** is a note that says what kind of value belongs in a name; a **linter** flags code that breaks a rule; a **formatter** rewrites the layout of code.

### Clean Python

**1. What does clean, production-quality Python look like to you?**
Hint: small functions with one job and clear names; data in, data out; one place per choice; hints, docstrings, tests; machines check layout and types; give an example.

**2. You get a 500-line training script. How do you refactor it without breaking it?**
Hint: first a way to see if anything changed (run it, save the output, or a test); then small steps; keep old names; settings object, train, evaluate, CLI.

**3. Python does not check type hints. Why write them, and how do you add them to an old code base?**
Hint: tools and readers use them; gradual typing; what mypy skips; stubs; `--strict` as the goal.

**4. What is the difference between a linter, a formatter and a type checker? Where do you run them?**
Hint: layout, rules, kinds of values; before every change and in the automatic check; how strict, and how you decide.

**5. How do you pass the settings of a training job?**
Hint: one typed, frozen object with defaults, checked when made; from the command line or a file; recorded with the run.

**6. What is the src layout? What is the difference between a module and a package, and what does `python -m` do?**
Hint: file, folder with `__init__.py`, editable install, `__name__ == "__main__"`, entry points.

### From the question banks

| Bank | Question | Where the answer is |
|---|---|---|
| ML 467 | Clean, typed and tested Python: what does it look like, and how do you get there? | Theory parts 2 to 8 (tests: part 5 and practice step 5); interview questions 1 and 3 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 116 | [Python that other people can read](phase-11-ship-the-first-model/116-python-that-other-people-can-read.md) | Build | 7/10 | 9/10 | 2027-05-03 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 1 and 3 of the practice (put the next free number in the first column):

```
| N | 116 · Python that other people can read | The late-delivery model's code cut into Settings, train(), evaluate() and a CLI; same output before and after (diff: only the two timings); exam numbers now from product code | ROC-AUC 0.734282, Leo's list 76 of 930 (saving R$ 290), ECE 0.0535, Brier 0.03729 | mypy --strict on the package 14 → 0 problems (calls into shop_db excluded); ruff stricter set (E,F,I,B,UP,SIM,N): package 1 → 0, whole repository 524; ruff check 335 files 0.06 s; mypy 4.5 s cold, 0.2 s cached | `uv run python -m orbit.models.delivery.train --metrics` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 116: Python that other people can read"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Test the pipeline', theory part 7: "a type checker proves that every call passes the right kinds of values, on every line, without running anything; a test proves that the values are right, on the inputs you chose". This page uses both: mypy on the package, and 44 new tests.
*Why not the others:* A: a type checker never runs the code. C: the two are swapped. D: a call with the right kinds of values can still compute the wrong number; only a test sees that.

**2. D.** Taught in 'Python traps that interviewers love', practice step 4: ruff reported B006 for the list default (and B008 for a call in a default), and nothing for the alias, the shallow copy or the sorts, which look like ordinary code. On this page B008 came back, on `Settings()` as a default.
*Why not the others:* A, B and C: none of them is visible to a checker; only a test catches them.

**3. C.** Taught in 'Generators, decorators and context managers', theory part 8: `with` calls the object's `__enter__` at the start and its `__exit__` at the end of the block, in every case, also when the block raises. A psycopg connection closes itself there.
*Why not the others:* A: `with` does not change the speed of the query. B: a plain assignment does not clean up after an exception. D: an exception is hidden only if `__exit__` returns True, which a connection does not.

**4. A.** Taught in 'Python traps that interviewers love', theory part 4: "A function either changes its input in place and says so ... or it returns a new object and leaves its input alone ... Pipeline steps should do the second". `evaluate()` follows it: it reads the labels and probabilities and returns a new `Evaluation`.
*Why not the others:* B: a step that changes its input cannot be re-run or tested easily. C: a deep copy of everything cost about 15 times a shallow one in that page's run. D: both at once is the most confusing choice.

**5. D.** Taught in 'The first model, end to end', theory part 7: "What our file does **not** hold: which orders trained it, when, with which code, and what it scored." This page puts every choice of a run into one object, `Settings`, and every score into another, `Evaluation`, the two things a record of a run will need ('Track every experiment').
*Why not the others:* A, B and C: the medians, the weights and the scaling are exactly what the file holds: the trained pipeline.

**6. B.** Taught in 'The threshold is a business decision': Leo's team can call one order in twenty, 930 of the exam's 18,603 orders over its 90 days, about ten a day, never "930 calls a day". It is `Settings.call_share = 0.05` now.
*Why not the others:* A and C: the exam is three months long. D: the team cannot call every late order, and nobody knows in advance which ones are late.

**7. D.** Taught in 'Is 70% really 70%? Calibration', theory part 2: with bins of equal width, "97% of the orders fall into the first two bins, and six bins hold one order or none". Bins with the same number of orders (the tenths of the probabilities) give each gap about 1,860 orders of evidence. `calibration_error()` on this page uses them, with 10 bins (`Settings.calibration_bins`).
*Why not the others:* A: scikit-learn offers both (`strategy="uniform"` and `"quantile"`). B: the point is evidence per bin, not a smaller number. C: the ECE depends on the bins; that page showed it moving with their number and kind.

**8. A.** Taught in 'An honest exam: validation': on the exam, once, model B scored 0.7098 against 0.7343 (paired bootstrap −0.034 to −0.014); the random split's +0.036 came from mixing months and sellers. So the product keeps the plain model, which is why `Settings.features` holds the three inputs only.
*Why not the others:* B: that was the cheating random split's promise. C: the two models differ by 0.0245. D: model B gave every exam order a probability; it was scored.

**9. B.** Taught in 'A small pipeline: read, check, write', theory: "when the file is started with `python -m`, Python names the running module `__main__`", so the logger was called `__main__` and its lines never reached the log file; the module writes its logger's name out. The same fact is why `train.py` ends with `if __name__ == "__main__": main()` (theory part 9 here).
*Why not the others:* A: that is the name when the module is imported, not when it is run. C: `__name__` is never None. D: Python uses the full dotted name or `__main__`, never the bare file name.

**10. C.** Taught in 'Randomness you can repeat': "Seeding NumPy's old global generator with `np.random.seed()` and assuming the numbers are fixed, while a library also draws from it" is a common mistake; "You pass `rng` to every function that needs randomness, so it is visible who draws from it." The late-delivery model draws no random numbers at all, which is why `Settings` has no seed (theory part 4).
*Why not the others:* A: speed is not the reason. B: `default_rng(seed)` repeats the same numbers for the same seed; that is its point. D: they are different generators (PCG64 against the old Mersenne Twister) with different reach.

### Answers: quiz after

**1. B.** Theory part 3: "only two lines differed, the two timings (training took 162 ms in one run and 112 ms in the other; one prediction 2.13 ms and 2.37 ms). Every count, share and probability was the same." Timings move with the load of a shared server; the numbers of the model do not.
*Why not the others:* A: Leo's list held 76 of 672 late orders both times. C: the timings change on every run, even of the same code. D: the file was 2,042 bytes both times; passing a seed would have changed it by one byte, one reason there is none.

**2. C.** Theory part 4: `frozen=True` made `settings.alpha = 3.0` raise `FrozenInstanceError`; a new one is made with `dataclasses.replace(settings, alpha=10.0)`. And because nobody can change it, one shared `DEFAULTS` object is a safe default value.
*Why not the others:* A: frozen changes nothing about training speed. B: dataclasses are not frozen unless you ask (`PartnerSettings` of the partner service is not). D: writing to a file has nothing to do with it.

**3. A.** Theory part 4: frozen stops only the replacing of a field, not changes inside a list it holds, and a dataclass refuses a list as a default (`ValueError: mutable default ... use default_factory`, 'Python traps that interviewers love'). A tuple cannot change at all. `train()` turns it into a list where pandas needs one: `list(settings.features)`.
*Why not the others:* B: scikit-learn reads the columns of a table; the code passes it a list. C: printing is not the point. D: a list would be the one way to change a frozen object's inputs.

**4. D.** Theory part 8: "ruff reads one file at a time, and in `train.py` it could not see that `Settings` is frozen". In a file with both, B008 stayed quiet. The suggested fix, a module-level object, is `DEFAULTS = Settings()` at the bottom of `settings.py`.
*Why not the others:* A: no rule depends on the size of a file. B: the call is harmless in both places, because the object is frozen; ruff could tell in one place only. C: ruff checks every file on every run (it keeps a cache only to skip unchanged files faster).

**5. D.** Theory part 7: "That 'Success' meant less than it says: functions without hints were not looked into, and every pandas or scikit-learn value was `Any`." `--strict` found 14 problems, mostly missing hints.
*Why not the others:* A: a type checker sees only mistakes of kind, and here hardly those. B: scikit-learn ships no hints; mypy treated it as `Any`. C: hints never replace tests; a call with the right kinds can compute the wrong number.

**6. B.** Theory part 7, "The one real gap it found": `cursor.description` is `None` for a statement that returns no rows; the list of names would fail with `'NoneType' object is not iterable`. Now the loaders raise `ValueError: the query returned no columns`. Our SELECT queries never hit it: a confusing crash tomorrow, not a crash today.
*Why not the others:* A: mypy checks kinds of values, not numbers; the exam numbers did not move. C: nothing about dates came up. D: the loaders only read.

**7. C.** Theory part 8: a formatter "rewrites the layout of the code ... without changing what it does"; a linter "flags lines that break a rule ... some of its findings it can fix itself". ruff does both: `ruff format` and `ruff check`.
*Why not the others:* A: only the formatter is limited to layout. B: neither runs tests or mypy. D: it is the other way round, roughly: the linter finds likely bugs; the formatter does not shorten code.

**8. A.** Theory part 8: 524 findings over 335 files, "Almost all of them are in labs and tests that written pages show and explain"; the default 407 rules already include sorted imports, modern syntax and most of bugbear. The package itself passes the stricter set.
*Why not the others:* B: ruff reads its settings from `pyproject.toml` (`line-length = 100`). C: it found 524 on the whole repository and one in our package before the changes. D: lint rules do not change how fast the program runs.

**9. A.** Theory part 9: `python -m orbit.models.delivery` said `'orbit.models.delivery' is a package and cannot be directly executed`. A package runs only through a `__main__.py` file; we did not add one, the command stays `python -m orbit.models.delivery.train`.
*Why not the others:* B: Python does not guess which module to run. C: nothing runs all the modules of a package. D: `help()` prints a docstring; `-m` runs code.

**10. C.** Theory part 9, "Entry points": the line would make `uv sync` write `orbit-train` into `.venv/bin/`, which calls `main()` with no arguments; `main(argv=None)` then reads the typed words. "We did not add one: every page uses the `python -m` command."
*Why not the others:* A: running something every night is a scheduler's job ('Run it every night: cron'). B: the module keeps its name; the line only adds a command. D: nothing is sent to a server; the prediction service is a later page of this phase.

### Answers: interview questions

#### 1. What does clean, production-quality Python look like to you?

- **Readable by a stranger in minutes.** Small functions that do one thing, with names that say what (`train`, `evaluate`, `report_lines`); a `main()` that reads like a table of contents. On Orbit's late-delivery model, a 51-line `main()` that trained, scored and printed became five lines that call `end_to_end()`.
- **Data in, data out.** Functions return values; printing, files and the database stay at the edges. Our `evaluate()` returns a frozen `Evaluation` (AUC 0.7343, 76 of 930 on Leo's list, ECE 0.0535) that tests, a tracking tool or a service can read.
- **One place per choice.** A typed, frozen settings object with defaults and checks, instead of numbers spread over files (we had the 5% share of calls under two names in two files).
- **Typed.** Hints on every public function, checked by mypy; aim for `--strict` on your own packages, be honest with `Any` where a library has no types.
- **Tested.** Unit tests on made-up data that need no database; behavior tests for models.
- **Machines check the boring parts.** A formatter and a linter (ruff) before every change and in the automatic check, so reviews discuss ideas.
- **Kind to the next reader.** Docstrings that say what goes in, what comes out and why a strange choice was made; no setting that does nothing; old names kept when others import them.

#### 2. You get a 500-line training script. How do you refactor it without breaking it?

1. **First, a safety net.** Run it and save the output (or the metrics and a few predictions) as the reference; if it is slow, run it on a small sample. Add a test that compares with the reference.
2. **Find what other code uses.** Grep for every name and command that others call; those stay, with thin aliases if they move.
3. **Small steps, check after each.** Pull out the choices into a settings object; split loading, training, evaluating and printing into functions; make the evaluation return a result object; leave printing in `main()`.
4. **Make the pieces testable.** Let `train()` take the data as an argument so tests can pass made-up data.
5. **Compare again.** We ran the command before and after and diffed: only the timing lines differed. Then run every script that imports the module.
6. **Then improve**, in separate changes: hints, docstrings, linter rules. Never mix "move code" and "change what it does" in one step.

#### 3. Python does not check type hints. Why write them, and how do you add them to an old code base?

- **Why:** they document what goes in and out where a reader looks first; editors complete and warn with them; a type checker finds a whole class of mistakes on every line without running anything (on our package: four typos found at once, and `cursor.description` being `None` for a statement without rows).
- **How:** gradual typing. Start with the public functions of the code you own; run mypy; it does not look inside unhinted functions, so "Success" early on means little. Install stubs where they exist (pandas-stubs); for libraries without them (scikit-learn, joblib) accept `Any` per module rather than turning the check off everywhere. Aim for `--strict` on your own packages, one package at a time. Use `Any` on purpose and say why, `ArrayLike` for array inputs, `TYPE_CHECKING` for imports only the checker needs.
- **Limits:** hints check kinds, not values; tests still check that the numbers are right.

#### 4. What is the difference between a linter, a formatter and a type checker? Where do you run them?

- **Formatter** (ruff format, black): rewrites layout into one fixed style, without changing behavior. Ends arguments about commas.
- **Linter** (ruff check, flake8, pylint): flags rule breaks: unused imports, mutable defaults, a call in a default, unsorted imports, likely bugs. Some it fixes.
- **Type checker** (mypy, pyright): reads hints and checks every call and return against them, without running.
- **Where:** in the editor while writing, before every change (a pre-commit hook), and in the automatic check that blocks a merge. They are cheap: ruff checked our 335 files in 0.06 s; mypy took 4.5 s cold and 0.2 s with its cache.
- **How strict:** measure first. ruff 0.17 runs 407 rules by default; a stricter set found 1 problem in our package and 524 in the repository, mostly long lines in lab scripts, so we kept the default and fixed the package. Turn rules on when they catch bugs, not when they only restyle working code.

#### 5. How do you pass the settings of a training job?

- **One typed object** with every choice (inputs, cut date, regularization, threshold, share of calls, number of bins, output path), with defaults that reproduce the current model. A frozen dataclass: it cannot be changed halfway through a run, it compares field by field, and `dataclasses.asdict()` turns it into a dict to record.
- **Checked when made** (`__post_init__`): a negative penalty or a threshold of 1.5 stops the run before data is loaded.
- **Filled from the outside** by a CLI (argparse) or a config file (YAML, TOML); environment variables for secrets, never in the file.
- **No hidden defaults** (we named scikit-learn's alpha = 1.0 and the threshold 0.5 that hid inside `predict()`), and no setting that does nothing (no seed in a model without randomness).
- **Recorded with every run** and with the model, so the run can be repeated ('Track every experiment', 'Which model is the real one? A registry').

#### 6. What is the src layout? What is the difference between a module and a package, and what does `python -m` do?

- **Module:** one `.py` file, imported by its dotted path (`orbit.models.delivery.train`). **Package:** a folder of modules with `__init__.py`, which runs on first import (ours hold a docstring that lists the modules).
- **src layout:** installed code lives in `src/`; the project is installed in editable mode (a `.pth` file points to `src/`), so imports work from anywhere, always read the current code, and tests use the installed package, not whatever happens to sit in the current folder.
- **`python -m package.module`:** runs a module by its import name inside its package; its `__name__` is `"__main__"`, so `if __name__ == "__main__": main()` runs only then. A package needs a `__main__.py` to be run this way.
- **Entry points:** `[project.scripts]` in `pyproject.toml` turns a function such as `main()` into a command installed in the environment's `bin/`; write `main(argv=None)` so it works both as an entry point and from tests.

<!-- nav:start -->
**Previous:** [115 · Review: text-to-SQL](../phase-10-text-to-sql/115-review-text-to-sql.md) · **Next:** [117 · Tests for machine learning code](117-tests-for-machine-learning-code.md) · [Phase 11: Ship the first model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Orbit has a console, with three tabs to click.* (The Orbit console, in 5 iterations)
<!-- nav:end -->
