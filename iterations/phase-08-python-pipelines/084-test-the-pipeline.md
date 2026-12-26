# 084 · Test the pipeline

`DE` · `Build` · [Phase 08: The first pipeline](README.md) · 30 minutes

**Goal:** write the tests that Orbit's orders pipeline was missing: the strange files that real partners send sooner or later (an empty file, a repeated row, a date written the wrong way, a file saved by Excel), a whole run from the shop's files to the lake, and checks on the data the pipeline stored. Write the tests first, run them against the pipeline as it was, report honestly which ones failed, and repair each gap they found in the smallest way.

**You will learn:** what a test is and the three kinds a pipeline needs (unit tests, integration tests, data tests); how pytest finds tests, what `assert` prints when it fails, and how to run one test, a group (`-k`) or stop at the first failure (`-x`); fixtures (`tmp_path`, a fixture of your own that writes a drop file, a fixture that cleans up after the test, and `conftest.py`); `parametrize`, which runs one test on many inputs; the edge cases of a file of orders; type hints, which Python does not check, and what a type checker does with them; and what makes a test good: fast, independent, one reason to fail, and named for the behaviour it checks.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run ...` runs a command with them ('Setup and first LLM call').
- **The orders pipeline:** the program of 'A small pipeline: read, check, write', [`src/orbit/pipelines/orders_pipeline.py`](../../src/orbit/pipelines/orders_pipeline.py). Every night it reads one CSV file of the day's orders (the **drop**), checks every row against rules, writes the good rows into Orbit's **data lake** (the folder `data/lake/`) and the refused ones, with their reasons, next to them.
- **Unit test, edge case, assert:** a **unit test** is a small function that checks one piece of code on one input whose right answer is known; an **edge case** is an input at the border of what the code expects, where code breaks most often; `assert x == y` stops the test with an error when the two differ ('Drill: two numbers that add up').
- **pytest:** the tool that finds and runs the tests of the project: `uv run pytest`.

> **From Sam, finance:** In March a partner sent us a file in which the same order appeared twice, and our report counted its 1,200 reais twice. Nobody noticed for three weeks. Before I sign the monthly numbers that come from the new orders pipeline, I want proof that it was tried on the strange files that will certainly come one day, and that something checks what it stored every night. Please show me which strange files it handles today, and fix the ones it does not.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the new tests, break the pipeline on purpose and watch a test catch it, check the lake | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the pipeline you are going to test ('A small pipeline: read, check, write') and about testing as earlier pages did it: regression tests and fakes ('The eval harness and the gate'), tests written first ('Drill: two numbers that add up'), and tests that need no database ('Meet the data: load the shop into Postgres'). One comes from the keys of a table ('Keys and normal forms'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 084` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **pipeline** is a program that fetches data, checks it and stores it, every night; a **drop** is the file another system leaves for it; an **exception** is Python's signal that something cannot go on; a **test** is a small program that checks another program.

**1.** *(review: 'A small pipeline: read, check, write')* A normal run logs `in=358 good=347 rejected=11`. One night the log says `in=358 good=340 rejected=11`. What does that mean?

- A. Nothing: the counts never have to add up
- B. Seven rows went missing inside the pipeline: every row read must come out either good or rejected, so a gap points to a bug
- C. Seven rows were duplicates and were removed on purpose
- D. The file had seven empty lines

**Your answer:**

**2.** *(review: 'A small pipeline: read, check, write')* A colleague wraps the handling of each row in `try: ... except Exception: pass`. What is wrong with it?

- A. Nothing: it keeps the run going, which is what a pipeline must do
- B. It **swallows** every error, the bugs of our own code included: the run "succeeds", rows silently go missing, and nobody ever learns why
- C. It makes the run much slower
- D. Python does not allow `pass` inside `except`

**Your answer:**

**3.** *(review: 'A small pipeline: read, check, write')* Where does the orders pipeline catch its exceptions?

- A. In every function, so that no exception ever leaves a function
- B. In `validate_row()`, around all of its rules at once
- C. Nowhere: every exception stops the program with a traceback
- D. Only at the top, in `main()`: the two kinds it expects (a missing file, a `PipelineError`) become an ERROR line and exit code 1; anything else is logged with its traceback and raised again

**Your answer:**

**4.** *(review: 'A small pipeline: read, check, write')* The pipeline checks that every purchase time is on the day of the file. Where does it get that day, and what happens with a file called `orders.csv`?

- A. From the computer's clock; the file is read as today's
- B. From the first row of the file; the file is read normally
- C. From the newest purchase time in the file; nothing special happens
- D. From the file's name, `orders_2018-08-01.csv`; a name without a day raises `PipelineError` and the run stops, because the rows cannot be checked without it

**Your answer:**

**5.** *(review: 'The eval harness and the gate')* What is a **regression test**?

- A. A test that predicts numbers with a regression line
- B. A test that runs only once, before the first release
- C. A check that runs again after every change, so that something that worked and stops working (a **regression**) is caught before users meet it
- D. A test that a person does by hand

**Your answer:**

**6.** *(review: 'The eval harness and the gate')* The language model can answer the same question with different words. How did that page test the code of the harness around it?

- A. It ran every test against the real model and accepted any answer
- B. It did not test that code at all
- C. With **fakes**: a fake model server answers with fixed text, so 25 tests run in under a second and check the code, which is deterministic even when the model is not
- D. It ran each test ten times and took the most common result

**Your answer:**

**7.** *(review: 'Keys and normal forms')* In the big sheet with one row per order item, which columns name exactly one row (a **candidate key**: a set of columns that decides every other column, with nothing to spare)?

- A. `order_id` alone
- B. `order_item_id` alone
- C. (`order_id`, `order_item_id`, `price`)
- D. (`order_id`, `order_item_id`): an order can have several items, and the item number alone is only 1, 2, 3 in every order; of all 91 sets of one or two columns, only this pair was different in every row

**Your answer:**

**8.** *(review: 'Drill: two numbers that add up')* In **test-driven development** (TDD), what does the step called "red" mean?

- A. The code has a security problem
- B. The test file was deleted
- C. You write a test before the code, and it fails, because the code does not exist yet or does not do the new thing; then you write code until it passes ("green") and tidy it ("refactor")
- D. The tests take too long

**Your answer:**

**9.** *(review: 'Meet the data: load the shop into Postgres')* The 17 tests of the shop's loader need no database, no Docker and no internet. What do they do instead?

- A. They write the first two lines of each real CSV file into a temporary folder and check the columns, the order of the foreign keys, the reading of `.env`, and that a ZIP with a file like `../evil.csv` is refused before anything is written
- B. They start a small PostgreSQL for each test
- C. They only check that the loader's file can be imported
- D. They are skipped unless the database is running

**Your answer:**

**10.** *(review: 'A small pipeline: read, check, write')* The pipeline computes `item_total` = price + freight with Python's `Decimal`, not with `float` (Python's usual number with a decimal point). Why?

- A. `Decimal` is exact for money: 149.50 + 8.30 is exactly 157.80, while with `float` 0.1 + 0.2 gives 0.30000000000000004
- B. `Decimal` is faster than `float`
- C. `float` cannot hold numbers with two decimals
- D. The csv module returns `Decimal` values by itself

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a test is, how pytest runs tests, the tools that make tests short (fixtures and parametrize), the strange inputs of a pipeline and what they found in ours, tests of a whole run and of the stored data, type hints, and what makes a test good. Every new word is explained the first time it appears.

### 1. A test is a small program that checks another program

A **test** is a small program that runs a piece of your code on an input whose right answer you know, and complains if the answer is different. 'Drill: two numbers that add up' wrote such tests for one function. A pipeline needs three kinds, and an everyday picture helps to tell them apart. Think of a bicycle factory:

| Kind of test | The bicycle factory | In the pipeline | Ours |
|---|---|---|---|
| **Unit test** | check each part alone: does this brake grip? | one function on one small input: does `validate_row()` refuse a price of `-1`? | most of the 63 tests |
| **Integration test** | ride the whole bicycle on a test track | the parts working together: a whole run, from the shop's files through the command line to the files in the lake | 3 tests |
| **Data test** | inspect every bicycle that leaves the factory | a check on the data the pipeline **stored**, after a real run, every night | `check_output()` and the command `check-output` |

The first two check the **code** on inputs we made up. The third checks the **data**: it runs on the real output, so it also catches what nobody thought of when writing the tests. You need all three: a unit test tells you exactly which function broke, but it cannot see that two parts disagree; an integration test sees that, but when it fails it does not say where; and only a data test sees what really happened last night.

Teams usually have many unit tests, fewer integration tests and a few slow tests of the whole system. Drawn with the many at the bottom, this is called the **test pyramid**: unit tests are cheap, so you write lots of them.

### 2. pytest: how it finds tests, and what it prints

**pytest** is the tool that runs the tests of this project. When you type `uv run pytest`, it:

1. **looks in the folder `tests/`** (the setting `testpaths = ["tests"]` in `pyproject.toml`, the file that describes the project);
2. **opens every file whose name starts with `test_`** (or ends with `_test.py`), such as `tests/test_pipelines_orders_edge_cases.py`;
3. **runs every function whose name starts with `test_`** in those files (and the `test_` methods of classes whose name starts with `Test`);
4. a test **passes** if it ends without an exception, and **fails** if an `assert` is false or anything else raises.

So naming is the whole registration: a function called `check_repeated_rows()` is never run; `test_a_repeated_row_is_stored_once()` is.

**What `assert` prints.** pytest rewrites `assert` lines when it loads a test file, so that a failure shows the values on both sides, not only "False". This is what we saw when a repeated row was stored twice:

```
>       assert (result.rows_in, result.rows_good, result.rows_rejected) == (21, 20, 1)
E       assert (21, 21, 0) == (21, 20, 1)
E         At index 1 diff: 21 != 20
```

The line with `>` is the failing line; the lines with `E` say what was different: 21 good rows instead of 20. You can add your own message after a comma, printed when the test fails: `assert reasons == ["bad_timestamp"], f"{stamp!r} was not refused"` gave `AssertionError: '2018-8-1 0:2:17' was not refused`.

**Running only some tests:**

| Command | What it runs |
|---|---|
| `uv run pytest` | every test of the project (over a thousand) |
| `uv run pytest tests/test_pipelines_orders_edge_cases.py` | one file |
| `uv run pytest tests/test_pipelines_orders_edge_cases.py::test_a_repeated_row_is_stored_once` | one test, named by its **node id**: the file, `::`, the function |
| `uv run pytest -k repeat` | the tests whose name contains "repeat" (small or capital letters alike); `-k "repeat and not key"` combines words |
| `uv run pytest -x` | stops at the first failure: useful when one broken thing makes fifty tests fail |
| `uv run pytest -q` / `-v` | fewer lines (one dot per test) / one line per test with its name |
| `uv run pytest --durations=3` | also lists the three slowest tests |

A trap with `-k`: it also matches the names of the file and folder, so `-k pipelines` selects every test in `test_pipelines_*.py`.

**Reading the output.** Each test prints one character: `.` passed, `F` failed (an assert was false or the code raised), `E` error (something went wrong while preparing the test, such as in a fixture), `s` skipped. At the end come the details of each failure and one summary line, such as `19 failed, 18 passed in 0.29s`. pytest itself ends with an **exit code** (the number a program gives back when it ends): 0 when every test passed, 1 when some failed, 5 when it found no tests at all. Scripts and the gate of 'The eval harness and the gate' read that number.

### 3. Fixtures: what many tests need, written once

Most tests of a pipeline need the same things: an empty folder, a drop file with some rows, a lake to write into. Copying that into every test makes tests long and hard to change. A **fixture** is a function marked `@pytest.fixture` that prepares one such thing. A test asks for it by naming it as a parameter, and pytest calls the fixture first and passes in what it returned. A good picture: the stage crew that sets up the scenery before each scene, so the actors only act.

**`tmp_path`, a fixture pytest gives you.** It is a new, empty folder for each test (under `/tmp/pytest-of-<your user>/`; pytest keeps the folders of the last three sessions, so you can look inside after a failure). Every test of this page writes its drop and its lake there. Two tests never share a file, and nothing ever touches `data/`.

**A fixture of your own that writes a drop file.** A fixture can return anything, also a function. Ours returns a small function that writes a drop into `tmp_path`, so each test still chooses its rows, the header, the encoding and the line end:

```python
@pytest.fixture
def write_drop(tmp_path):
    def write(rows, header=op.COLUMNS, encoding="utf-8", line_end="\r\n", name=NAME):
        path = tmp_path / name
        with path.open("w", newline="", encoding=encoding) as file:
            writer = csv.writer(file, lineterminator=line_end)
            writer.writerow(header)
            writer.writerows(rows)
        return path

    return write


def test_a_repeated_row_is_stored_once(write_drop, twenty_rows, lake):
    source = write_drop([*twenty_rows, twenty_rows[4]])  # line 6 again, as line 22
    result = op.run(source, lake=lake)
    assert (result.rows_in, result.rows_good, result.rows_rejected) == (21, 20, 1)
```

The test reads like a sentence: twenty good rows, then the fifth one again; expect 21 in, 20 good, 1 rejected. Fixtures can use other fixtures: `write_drop` asks for `tmp_path`, and `lake` is `tmp_path / "lake"`.

**A fixture that cleans up: `yield`.** Some things must be undone after the test. The pipeline's command line, `main()`, connects the loggers to a log file; if a test does not disconnect them, every later test keeps writing into that file. A fixture with `yield` instead of `return` does both: the code before `yield` is the **setup**, the value after `yield` goes to the test, and the code after it, the **teardown**, runs when the test ends, **even when the test failed**:

```python
@pytest.fixture
def cli():
    yield op.main  # the test gets main() and runs commands with it
    logger = logging.getLogger("orbit.pipelines")
    for handler in list(logger.handlers):  # then undo what main() set up
        logger.removeHandler(handler)
        handler.close()
    logger.propagate = True
```

**Scope.** A fixture runs again for each test that asks for it (its **scope** is "function", the default). `@pytest.fixture(scope="module")` runs it once per file and `scope="session"` once for the whole run: useful for something slow and read-only, such as loading a model, but then tests share it and can disturb each other.

**`conftest.py`.** pytest reads a file with this exact name by itself, before the tests of its folder, and the fixtures in it can be used by every test file in that folder and below, without an import. It is where you put fixtures that several test files share. We did not create one: only one file uses these fixtures, and a `conftest.py` in `tests/` would be read for all of the project's test files. When 'Idempotency: safe to run twice' needs `write_drop` too, that is the moment to move it into one.

### 4. parametrize: one test, many inputs

Eight ways to write a time wrongly would be eight almost identical test functions. `@pytest.mark.parametrize` writes the test once and gives it a list of inputs; pytest runs it once per input, and reports each run as a test of its own:

```python
@pytest.mark.parametrize(
    "stamp",
    [
        "2018-08-01T00:02:17",  # ISO 8601 with a T between day and time
        "2018-8-1 0:2:17",  # without the leading zeros
        "2018-08-01  00:02:17",  # two spaces in the middle
        "1533081737",  # seconds since 1970
    ],
)
def test_a_time_in_another_format_is_rejected(stamp):
    row = {**GOOD, "order_purchase_timestamp": stamp}
    assert op.validate_row(row, DAY) == ["bad_timestamp"], f"{stamp!r} was not refused"
```

(The file has eight such times; four are shown.) Each run gets an **id** in square brackets, made from its input: `test_a_time_in_another_format_is_rejected[2018-8-1 0:2:17]`. One failing input does not hide the others: all eight run, and the summary names exactly the ones that failed. Several parameters work the same way, `("price", "reasons")` with a list of pairs, and `ids=[...]` gives readable names when the inputs are long. Our new file has **18 test functions** that pytest runs as **37 tests**.

### 5. The strange inputs, and what they found

An edge case of a pipeline is a **file** or a **row** that is legal enough to arrive and strange enough to break something. The plan of this iteration named three: an empty file, a repeated row, a date in the wrong format. We added more, from what real partners send: a file saved by Excel, with a **BOM** (byte order mark: three invisible bytes, `EF BB BF`, that some programs write at the start of a UTF-8 file), other line ends, a file in an old Windows **encoding** (the rule that turns letters into bytes), an extra column, a huge price, blank lines, and the header twice (two drops glued together).

**Tests first, honestly.** We wrote all 37 tests before touching the pipeline, ran them against the module exactly as 'A small pipeline: read, check, write' left it, and got `19 failed, 18 passed in 0.29s`. Nine of the failures were expected: they test `check_output()`, a function that did not exist yet (the "red" step of TDD). The other **ten failures were real gaps**:

| Strange input | What the pipeline did | Verdict |
|---|---|---|
| an empty file (0 bytes), a header only | stopped the run, wrote nothing (already tested in 'A small pipeline: read, check, write'; our new test also checks the command's exit code 1) | right |
| a time written `2018-8-1 0:2:17`, or with two spaces | **accepted** it: Python's `strptime` is lenient and reads both | gap (2 tests) |
| a time with a T between day and time (the form of ISO 8601, the international standard for dates), without time, with fractions, hour 24, seconds since 1970 | rejected, `bad_timestamp` | right (6 tests) |
| a price of 100,000,000.00 | **accepted** it | gap (2 tests) |
| a price of 1 followed by 27 zeros | **crashed the run**: `decimal.InvalidOperation` in `transform()` | gap |
| the same row twice; the same item twice with another price; the same item with a space before its id | **stored both** | gap (3 tests) |
| a broken row, then the same item correct | stored the correct one | right |
| a file with a BOM | **refused the whole file**: the first column was read as `\ufefforder_id`, so the header check failed | gap |
| a file in the encoding cp1252 (old Windows) | **crashed** with `UnicodeDecodeError` instead of a clear `PipelineError` | gap |
| Windows line ends (`\r\n`) or Unix line ends (`\n`) | same result, right line numbers | right (2 tests) |
| an extra column, two columns swapped, names in capitals | stopped the run, wrote nothing | right: a changed header must stop the run (3 tests) |
| blank lines in the middle | skipped; line numbers of later rows stay true | right |
| the header line again in the middle | that one line rejected with five reasons, the rest loaded | right |

A detail we learned on the way: Python's `csv.writer` ends lines with `\r\n` unless told otherwise, so our own drops have always had Windows line ends. The Unix ones were the strange case.

**What changed in the pipeline's module**, one small change per gap, each turning its tests from red to green. All 26 tests of 'A small pipeline: read, check, write' kept passing, and on the drop of 1 August 2018 the run still gives 358 in, 347 good, 11 rejected, with the same reasons:

1. **A new rule, `too_large:<column>`**: a price or freight above `MAX_AMOUNT = 99,999,999.99` is rejected. Why that number: the shop's database stores prices as `numeric(10, 2)` (ten digits, two after the point), so a larger value cannot be true at all, which is the kind of rule 'A small pipeline: read, check, write' allows. It also removes the crash: `Decimal`'s rounding to cents keeps at most 28 digits, so a price of 27 digits or more raised an error in `transform()`. The dearest real item, 6,735.00, is far below the limit.
2. **A strict time**: before `strptime`, the time must match the exact shape `[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}` (a **regular expression**, a pattern for text: four digits, a dash, two digits, and so on). `strptime` still checks that the day and hour exist. Our first fix wrote the parsed time back with `strftime` and compared; it worked but made a run 18% slower (9.1 ms against 7.7), so we measured again with the pattern instead.
3. **A new reason, `duplicate_key`**: `run()` remembers the **key** of every good row, the pair (`order_id`, `order_item_id`) that names one item ('Keys and normal forms'), with spaces removed and the item as a whole number (new function `row_key()`). A good row whose key was already stored from the same file is rejected; the first one is kept. A broken row never takes a key, so a correct copy after it is still loaded. For an exact copy, keeping the first is certain; for two different versions of one item it is a choice, and the rejected file keeps the other version for a person to look at.
4. **A BOM is accepted**: `extract()` reads with the encoding `utf-8-sig`, which reads UTF-8 and drops a BOM at the start if there is one; a file without a BOM is read exactly as before.
5. **A file that is not UTF-8 stops the run with a clear message**: `extract()` turns `UnicodeDecodeError` into `PipelineError("... not UTF-8 text ...")`, so `main()` logs one ERROR line and ends with exit code 1, like every other bad file, instead of the traceback of an unexpected error.
6. **New: `check_output()` and the command `check-output`**, the data test of part 6.
7. **Type hints on three variables**, which a type checker asked for (part 7). Nothing else changed.

The price of the new checks, measured: one run of the drop of 1 August took 7.9 to 8.0 ms with the new module and 7.5 to 7.7 ms with the module of 'A small pipeline: read, check, write' (median of 15 runs each, six batches taken in turns on the same drop): about 5% more, 0.4 ms.

### 6. Integration tests and data tests

**An integration test of the whole run.** `test_from_the_shop_files_to_the_lake` goes the whole way, through the command line, as cron will one day: it writes a tiny made-up copy of the shop's two Olist files (100 orders of one item on 1 August, one order on 2 August), runs `make-drop 2018-08-01`, then `run` with `--lake` in its temporary folder, then `check-output`, and checks the exit codes (0, 0, 0), the files, the log line `in=111 good=100 rejected=11`, and that no made-up `fake` row reached the lake. It takes about 0.01 s, the slowest test of the file. Another integration test runs an empty drop through the command line and checks exit code 1, an ERROR line in the log, and an untouched lake.

**Data tests: check what was stored.** Unit tests check the code on fresh, made-up inputs. They cannot see what happens to the real lake over many nights. A **data test** (also called a **data quality check**) is a rule about the stored data that must hold after every run. The new function `check_output(path)` reads `data/lake/orders/orders.csv` and returns a list of `(line, problem)` pairs; an empty list means every row passed:

| Check on the stored rows | Problem name |
|---|---|
| the header is exactly the lake's columns | `wrong_header` |
| no value is empty | `missing:<column>` |
| price, freight and total are written with exactly two decimals | `bad_number:<column>` |
| prices and freights are not negative | `negative:<column>` |
| total = price + freight, exactly | `wrong_total` |
| every time is written like `2018-08-01 14:03:11` | `bad_timestamp` |
| every status is one of the eight, in small letters | `unknown_status` |
| no key (`order_id`, `order_item_id`) appears twice | `duplicate_key` |

And one rule that needs both outputs: **rows in = good + rejected**. The integration test counts the drop's rows and the rows in both lake files: 111 = 100 + 11. If they do not add up, rows were lost inside the pipeline.

**What a data test catches that unit tests cannot.** Run the pipeline twice on the same drop: every unit test still passes, because each starts in a new empty folder. But the lake now holds every row twice, the known weakness that 'Idempotency: safe to run twice' removes. `check-output` sees it at once: on the real drop of 1 August, after a second run, it reported `duplicate_key=347 (first lines: 349, 350, 351, 352, 353)` and exit code 1. That is Sam's March problem, caught on the first night instead of after three weeks.

In larger systems, data tests live in tools: dbt, the tool of 'Pipelines on a schedule', has ready tests called `unique`, `not_null`, `accepted_values` and `relationships` that run on every table after each load; Great Expectations is a Python library of such checks. The idea is ours: rules on the data, run after every load, that fail loudly.

### 7. Type hints: notes that Python does not check

A **type hint** says what kind of value a name should hold. In `def drop_day(path: Path) -> date:`, `path: Path` says "give me a `Path`" (Python's object for a file path) and `-> date` says "I give back a date". In `RunResult`, `rows_in: int` says the count is a whole number. Hints are written for people and tools, like the labels on the boxes in a storeroom.

**Python does not enforce them.** It reads the hints and runs the code anyway. We tried two wrong calls:

```
drop_day("orders_2018-08-01.csv")   ->  AttributeError: 'str' object has no attribute 'name'
check_file("358", 11, 0.10)         ->  TypeError: unsupported operand type(s) for /: 'int' and 'str'
```

The first gave a text instead of a `Path`; the error comes from deep inside the function, only when that line runs, and the message does not say what the caller did wrong. In a pipeline, that line may run for the first time at two in the morning.

**A type checker** is a tool that reads the code without running it and compares every call with the hints. **mypy** is the best-known one for Python (others: pyright, and ty from the makers of uv). It is **not installed in this project** (`uv run mypy` fails with `Failed to spawn: mypy`), and we did not add it. `uv run --with mypy mypy ...` downloads it into a temporary environment for one run (14.7 MB, kept in uv's cache). On the two wrong calls above, mypy 2.5.0 said, before anything ran:

```
error: Argument 1 to "drop_day" has incompatible type "str"; expected "Path"  [arg-type]
error: Argument 1 to "check_file" has incompatible type "str"; expected "int"  [arg-type]
```

On the pipeline's module itself, mypy first found three things: two empty containers without a hint (`reasons = Counter()`, and the set of keys in `check_output()`), so it could not tell what goes into them, and in `make_drop()` one name, `order`, used first for a row of the orders file and then for "a row or None". None of the three was a bug today, but the third is how bugs start. We added `reasons: Counter[str] = Counter()` and similar hints on the two sets of keys, and renamed the variable to `its_order`; mypy then said `Success: no issues found in 1 source file`.

Tests and types check different things: a type checker proves that every call passes the right kinds of values, on every line, without running anything; a test proves that the values are right, on the inputs you chose. "Clean, typed, tested" Python uses both, plus a **linter** (a tool that flags suspicious code and style, such as ruff, which this project runs).

### 8. What makes a test good

- **Fast.** Our 37 new tests take 0.11 s (median of 7 runs); with the 26 of 'A small pipeline: read, check, write', 63 tests take 0.15 s. Fast tests get run after every change; slow ones get skipped. The trick: tiny files in `tmp_path`, never the real Olist files or the big taxi file, no network, no database.
- **Independent.** Each test makes its own files and needs no other test to run first. pytest may run them in any order, one alone (`::name`), or a group (`-k`). A test that only passes after another one is a trap waiting for the day you run it alone.
- **One reason to fail.** `test_a_file_with_a_byte_order_mark_is_read` fails only if a BOM breaks the run. When it goes red, you know what broke without reading the code. A test that checks ten things fails for ten reasons, and its name cannot say which.
- **Named for the behaviour.** `test_a_broken_first_copy_does_not_block_a_good_second` says what must stay true; `test_run_3` says nothing. In the summary of a failure, the name is often all you read.
- **Deterministic.** The same code gives the same result every time: no clock, no randomness without a seed, no network.
- **It fails when the code is wrong.** A test that never fails proves nothing. The practice breaks the duplicate check on purpose: the 26 old tests all still pass, and 3 new ones go red. Checking tests by breaking the code is the **mutation testing** of 'Drill: two numbers that add up'.
- **A test can be wrong too.** One of ours failed after the fixes with `[(3, 'wrong_total')] == [(3, 'duplicate_key')]`: the row we planted had a new price but the old total, so it broke two rules and the check reported the first one. The code was right; the test was not. Read the message before changing code.

### Key terms

| Term | Meaning |
|---|---|
| **Test** | A small program that runs code on an input whose right answer is known, and fails if the answer differs |
| **Unit test** | A test of one piece of code, usually one function, on one small input |
| **Integration test** | A test of several parts working together, such as a whole run of the pipeline through its command line |
| **Data test (data quality check)** | A rule about the stored data that must hold after every run, such as "no key twice", checked on the real output |
| **Test pyramid** | Many fast unit tests at the bottom, fewer integration tests, a few slow tests of the whole system at the top |
| **pytest** | The tool that finds test files and functions named `test_...` and runs them |
| **Node id** | The full name of one test, `file::function`, used to run that test alone |
| **Fixture** | A function marked `@pytest.fixture` that prepares something tests need; a test asks for it by naming it as a parameter |
| **tmp_path** | pytest's fixture that gives each test a new empty folder |
| **Setup / teardown** | What a fixture does before the test / after it, even when the test failed (the code after `yield`) |
| **conftest.py** | A file pytest reads by itself; its fixtures can be used by every test file in its folder and below |
| **parametrize** | `@pytest.mark.parametrize`: run one test function once per input of a list, each as a test of its own |
| **Edge case** | An input at the border of what the code expects, where code breaks most often |
| **BOM (byte order mark)** | Three bytes, EF BB BF, that some programs write at the start of a UTF-8 file |
| **Encoding** | The rule that turns letters into bytes, such as UTF-8 or the old Windows cp1252 |
| **Regular expression** | A pattern for text, such as "four digits, a dash, two digits" |
| **Type hint** | A note in the code that says what kind of value a name should hold, such as `rows_in: int`; Python does not check it |
| **Type checker** | A tool, such as mypy, that reads the code without running it and reports calls that do not match the hints |
| **Mutation testing** | Checking the tests by breaking the code on purpose: a good test goes red |

### Common mistakes

- Testing only the happy path, the normal file, and never the empty, repeated, oversized or oddly encoded one.
- Tests that read the real data: slow, they break when the data changes, and they cannot be run on another machine.
- Tests that write into `data/` or share a folder, so that one test's leftovers change another's result. Use `tmp_path`.
- Changing the code until the new test passes without first seeing it fail: a test you never saw red may test nothing.
- One giant test that checks everything: it fails for many reasons and its name explains none.
- Names such as `test_1` or `test_run`: the summary of a failure tells you nothing.
- Only unit tests: every function is right, and the lake still holds every row twice after a second run. Add data tests on the output.
- Catching the problem in a test but leaving the real crash: a huge price must be a rejected row, not an exception at night.
- Accepting whatever a lenient parser accepts: `strptime` reads `2018-8-1 0:2:17`, and then the lake holds two ways of writing a time.
- Believing that type hints are checked when the program runs. They are not; a type checker or a test must do it.
- A fixture that changes something shared (logging, a global setting) without a teardown: later tests break in strange ways.
- A test that is wrong itself, and "fixing" correct code to make it pass. Read the failure message first.

### Read more

- pytest docs, [*How to use fixtures*](https://docs.pytest.org/en/stable/how-to/fixtures.html): fixtures, `yield` teardown, scopes, and `conftest.py`.
- pytest docs, [*How to parametrize fixtures and test functions*](https://docs.pytest.org/en/stable/how-to/parametrize.html): `parametrize` and its ids.
- pytest docs, [*How to use temporary directories and files in tests*](https://docs.pytest.org/en/stable/how-to/tmp_path.html): `tmp_path` and where the folders are kept.
- pytest docs, [*Good Integration Practices*](https://docs.pytest.org/en/stable/explanation/goodpractices.html): how pytest finds tests, and where to put them.
- Python docs, [*typing*](https://docs.python.org/3/library/typing.html): type hints, and the note that Python itself does not enforce them.
- mypy docs, [*Getting started*](https://mypy.readthedocs.io/en/stable/getting_started.html): what a type checker does and how to run it.
- The paper of this phase: Sergey Melnik and others, [*Dremel: Interactive Analysis of Web-Scale Datasets*](https://research.google/pubs/dremel-interactive-analysis-of-web-scale-datasets-2/) (VLDB 2010). It matters from 'Inside a Parquet file' on.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card, no database and no network are needed (except for the optional type check in step 5, which downloads mypy once).

### 1. Run the new tests, and read the output (2 min)

The new tests are in [`tests/test_pipelines_orders_edge_cases.py`](../../tests/test_pipelines_orders_edge_cases.py), a second file next to the tests of 'A small pipeline: read, check, write' ([`tests/test_pipelines_orders_pipeline.py`](../../tests/test_pipelines_orders_pipeline.py)), which check each rule once. **pytest** (the tool that finds and runs tests) runs both with the rest of the project when you type `uv run pytest`. First this file alone:

```bash
uv run pytest tests/test_pipelines_orders_edge_cases.py
```

What we got: a line `collected 37 items`, then 37 dots (one per test that passed) and `37 passed in 0.11s`. Now the other ways to choose tests:

```bash
uv run pytest tests/test_pipelines_orders_edge_cases.py -v -k repeat
uv run pytest "tests/test_pipelines_orders_edge_cases.py::test_a_file_with_a_byte_order_mark_is_read"
uv run pytest tests/test_pipelines_orders_edge_cases.py --collect-only -q | head -5
uv run pytest tests/test_pipelines_orders_edge_cases.py --durations=3
```

- `-v -k repeat` lists by name the tests whose names contain "repeat": 3 of 37 (`collected 37 items / 34 deselected / 3 selected`). One of them is about `check_output`, because its name contains "repeated".
- `::test_...` runs one test, by its **node id** (file, `::`, function).
- `--collect-only -q` lists the tests without running them: the first lines show the ids made by `parametrize`, such as `test_a_time_in_another_format_is_rejected[2018-8-1 0:2:17]`.
- `--durations=3` names the slowest: `test_from_the_shop_files_to_the_lake`, 0.01 s; all others below 0.005 s.

### 2. Read the test file (2 min)

Open [`tests/test_pipelines_orders_edge_cases.py`](../../tests/test_pipelines_orders_edge_cases.py). Read in this order:

- **The fixtures** (functions marked `@pytest.fixture`, which prepare what tests need): `lake`, `twenty_rows` (20 good rows, so one strange row is 5%, under the 10% limit), `write_drop` (returns a function that writes a drop file into `tmp_path`, pytest's empty folder per test), and `cli` (gives the test `main()` and, after `yield`, disconnects the logging that `main()` set up).
- **`test_a_time_in_another_format_is_rejected`** and **`test_price_limits`**: `parametrize` with eight times and five prices.
- **The repeated rows**, four tests, and **the strange files**: BOM, line ends, another encoding, a changed header, blank lines, a second header.
- **`tiny_shop` and `test_from_the_shop_files_to_the_lake`**: the integration test, through the command line.
- **The data tests** at the end: `test_the_data_test_catches_a_second_run`, and one planted problem per check of `check_output()`.

Then open the pipeline, [`src/orbit/pipelines/orders_pipeline.py`](../../src/orbit/pipelines/orders_pipeline.py), and find the changes of theory part 5: `MAX_AMOUNT` and `TIMESTAMP_SHAPE` near the top, `utf-8-sig` and `UnicodeDecodeError` in `extract()`, `too_large` in `validate_row()`, `row_key()` and `keys` in `run()`, and `check_output()` before `make_drop()`.

### 3. Break the pipeline on purpose, and watch a test go red (3 min)

A test proves something only if it fails when the code is wrong. Break the check for repeated rows. In `run()`, find the line

```python
if key in keys:
```

and change it, in your editor, to

```python
if False and key in keys:
```

(`False and ...` is always false, so no row is ever a repeat.) Save, and run both test files of the pipeline, stopping at the first failure with `-x`:

```bash
uv run pytest tests/test_pipelines_orders_pipeline.py tests/test_pipelines_orders_edge_cases.py -x
```

What we got (shortened):

```
tests/test_pipelines_orders_pipeline.py ..........................       [ 41%]
tests/test_pipelines_orders_edge_cases.py ..............F
______________________ test_a_repeated_row_is_stored_once ______________________
>       assert (result.rows_in, result.rows_good, result.rows_rejected) == (21, 20, 1)
E       assert (21, 21, 0) == (21, 20, 1)
E         At index 1 diff: 21 != 20
FAILED tests/test_pipelines_orders_edge_cases.py::test_a_repeated_row_is_stored_once
!!!!!!!!!!!!!!!!!!!!!!!!!! stopping after 1 failures !!!!!!!!!!!!!!!!!!!!!!!!!!!
========================= 1 failed, 40 passed in 0.14s =========================
```

All 26 tests of 'A small pipeline: read, check, write' passed with the broken check: none of them has a repeated row. Without `-x`, three new tests fail (the three that store a repeat). **Change the line back** to `if key in keys:`, and run again: `63 passed`. This is how the gaps looked before the fixes, too: the same kind of red, ten times, before the change of theory part 5 turned each one green.

### 4. A data test on the lake (2 min)

Make the drop of 1 August (the same file as in 'A small pipeline: read, check, write'), run the pipeline into a lake in a temporary folder, `/tmp/lake-084`, so that your real lake in `data/lake/` stays as it is, and check what was stored:

```bash
uv run python -m orbit.pipelines.orders_pipeline make-drop 2018-08-01
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-01.csv --lake /tmp/lake-084 --mode append
uv run python -m orbit.pipelines.orders_pipeline check-output --lake /tmp/lake-084
echo "exit code: $?"
```

(`check-output` is the new command: it runs `check_output()` on the lake's orders file; `$?` holds the **exit code** of the last command. `--mode append` asks for the way of writing of 'A small pipeline: read, check, write', adding to the end of one file; 'Idempotency: safe to run twice' later makes a safer way the default.) The run still says `in=358 good=347 rejected=11`, as before the changes, and the check says:

```
... INFO orbit.pipelines.orders_pipeline output check passed: file=/tmp/lake-084/orders/orders.csv problems=0
exit code: 0
```

Now run the pipeline a second time on the same drop, and check again:

```bash
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-01.csv --lake /tmp/lake-084 --mode append
uv run python -m orbit.pipelines.orders_pipeline check-output --lake /tmp/lake-084
echo "exit code: $?"
```

```
... ERROR orbit.pipelines.orders_pipeline output check failed: file=/tmp/lake-084/orders/orders.csv duplicate_key=347 (first lines: 349, 350, 351, 352, 353)
exit code: 1
```

The second run appended all 347 rows again: every unit test still passes, and the data test catches it. Line 349 is the first row of the second run (line 1 is the header, lines 2 to 348 the first run). Delete the temporary lake: `rm -r /tmp/lake-084`.

### 5. Type hints, and the whole suite (1 min)

Optional, needs the network once: run a **type checker** (a tool that compares every call with the type hints without running the code) on the pipeline. mypy is not part of this project; `--with mypy` downloads it into a temporary environment for this one command:

```bash
uv run --with mypy mypy src/orbit/pipelines/orders_pipeline.py
```

We got `Success: no issues found in 1 source file` (mypy 2.5.0), after the three small fixes of theory part 7. Then run every test of the project, the way you will after every change from now on:

```bash
uv run pytest -q
```

At the time of writing it ran about 1,100 tests in 56 s (median of 3 runs; the number grows with every iteration, and the slow part is the tests of other phases, not ours). It ends with one line such as `1100 passed, 7 skipped in 56.23s`; the skipped ones need a table or a database extension that was not there on our server (they say which when you add `-rs`), and the tests marked for a graphics card are left out unless you ask for them with `-m gpu`.

### What you built

- 37 new tests of the orders pipeline (18 test functions), with fixtures of your own and `parametrize`: the strange inputs, two integration tests through the command line, and the data tests: [`tests/test_pipelines_orders_edge_cases.py`](../../tests/test_pipelines_orders_edge_cases.py)
- Five gaps found by those tests and repaired in [`src/orbit/pipelines/orders_pipeline.py`](../../src/orbit/pipelines/orders_pipeline.py): the rule `too_large`, a strict check of how a time is written, the reason `duplicate_key`, files with a BOM, a clear error for a file that is not UTF-8
- A data test that runs on the real lake: `check_output()` and the command `check-output`, which ends with exit code 1 when the stored rows break a rule

**For the assistant:** the module's public names after this iteration: new `MAX_AMOUNT`, `TIMESTAMP_SHAPE`, `row_key(row) -> (order_id, item number)`, `check_output(good_path) -> list[(line, problem)]`, the command `check-output [--lake]`; new reasons `too_large:<column>` and `duplicate_key`; `extract()` reads `utf-8-sig` and raises `PipelineError` for a file that is not UTF-8. The fixtures `write_drop`, `twenty_rows`, `lake`, `cli` and `tiny_shop` live in the new test file; move them into `tests/conftest.py` when a second file needs them.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **test** is a small program that checks another program; **pytest** is the tool that runs the tests; a **fixture** prepares something a test needs; a **drop** is the day's file of orders; the **lake** is the folder where the pipeline stores its output.

**1.** How does pytest know which functions are tests?

- A. By their names: it opens the files whose names start with `test_` in the folder `tests/` (set by `testpaths` in `pyproject.toml`) and runs the functions whose names start with `test_`
- B. Every function in the project is run as a test
- C. Each test must be listed in a file called `tests.txt`
- D. Only functions that contain `assert` are run

**Your answer:**

**2.** `test_a_time_in_another_format_is_rejected` is written once, with `@pytest.mark.parametrize` and a list of eight times. What does pytest do with it?

- A. It runs the eight times inside one test, which fails as a whole if one time fails
- B. It runs the test eight times, once per time, each reported as a test of its own with an id in square brackets, so one failing time does not hide the others
- C. It picks one of the eight at random on each run
- D. It runs only the first time of the list

**Your answer:**

**3.** Every test of this page writes its drop and its lake into `tmp_path`. What is `tmp_path`, and why use it?

- A. A folder inside `data/lake/`, so that the tests fill the real lake with test data
- B. A fixture of pytest that gives each test a new, empty folder: no test touches `data/`, and no test can see another test's files
- C. A setting that makes the tests faster by keeping files in memory
- D. A folder that all tests share, so that each test can read what the one before it wrote

**Your answer:**

**4.** The fixture `cli` has code after its `yield` line, which disconnects the logging that `main()` set up. When does that code run?

- A. Before the test starts
- B. Only when the test passed
- C. After the test ends, even when the test failed: it is the teardown, and without it the later tests would keep writing into the first test's log file
- D. Never: code after `yield` is ignored

**Your answer:**

**5.** Before this page, a drop file with a BOM (three bytes that Excel writes at the start of a UTF-8 file) was refused as a whole. Why, and what fixed it?

- A. The file was too big; a larger memory limit fixed it
- B. The BOM is not allowed in CSV files; the partner must remove it
- C. The rows had too many values; a new rule fixed it
- D. The first column was read as `\ufefforder_id`, so the header check failed; reading with the encoding `utf-8-sig` drops a BOM if there is one and reads other files as before

**Your answer:**

**6.** Before this page, `validate_row()` accepted the purchase time `2018-8-1 0:2:17`. Why, and what changed?

- A. The time is correct, so nothing changed
- B. The rule only checked the day, not the time
- C. `validate_row()` did not check times at all
- D. Python's `strptime` is lenient and reads it; now the time must first match the exact shape (four digits, a dash, two digits, ...), and only then does `strptime` check that the day and hour exist

**Your answer:**

**7.** Before this page, a price of 1 followed by 27 zeros reached `transform()`. What happened then, and what is the fix?

- A. The run crashed: `Decimal`'s rounding to cents keeps at most 28 digits and raised `InvalidOperation`. Now prices above 99,999,999.99, the largest the shop's database column `numeric(10, 2)` can hold, are rejected as `too_large:price`
- B. The price was stored as it was, and the fix rounds it
- C. The price was rejected as `negative:price`
- D. The whole file was refused, and the fix lets it through

**Your answer:**

**8.** You ran the pipeline twice on the same drop. All 63 tests still pass. What noticed the problem?

- A. The data test `check-output`: it found `duplicate_key=347` in the lake and ended with exit code 1. The unit tests start in a new empty folder each time, so they never see a second run on the same lake
- B. Nothing: there is no problem, running twice is fine
- C. The unit test of `validate_row()`
- D. The type checker

**Your answer:**

**9.** `drop_day()` has the type hint `path: Path`. What happens when someone calls `drop_day("orders_2018-08-01.csv")` with a text instead?

- A. Python refuses the call at once, because of the hint
- B. Python runs it anyway, and it fails inside the function with `AttributeError: 'str' object has no attribute 'name'`; a type checker such as mypy reports the wrong call before anything runs
- C. Python turns the text into a `Path` by itself
- D. It works, because hints are only comments

**Your answer:**

**10.** With `if key in keys:` changed to `if False and key in keys:`, the 26 tests of 'A small pipeline: read, check, write' all passed and 3 new tests failed. What does that show?

- A. That the old tests are wrong and must be deleted
- B. That the change is harmless
- C. That none of the old tests had a repeated row, and that the new tests do protect the rule: breaking the code on purpose (mutation testing) shows which tests would notice
- D. That pytest ran the tests in the wrong order

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Pipeline:** a program that fetches data, checks it and stores it, every night, without anyone watching.
- **Unit test / integration test / data test:** a check of one function / of several parts together / of the data that was stored.
- **pytest:** Python's most used test tool; a **fixture** prepares what tests need.

### Data engineering

**1. How do you test a data pipeline?**

*Think of the three kinds of tests, of what each one can and cannot see, of tiny input files, of the strange inputs, and of checks that run on the real output every night.*

**2. Write pytest tests for a transformation function.**

*Think of a fixture for the input, parametrize for many cases, one behaviour per test, the edge cases, and what you assert on.*

**3. What is a data test, and where would you run it?**

*Think of rules on the stored data (unique keys, no empty values, accepted values, totals that add up), of running them after every load, and of what happens when one fails.*

### Python and code quality

**4. Write tests and edge cases for your code.**

*Think of the list of edge cases you say out loud first, tests written before the code, and how you check that the tests themselves are good.*

**5. What does clean, typed, tested Python look like?**

*Think of small functions with one job, names, type hints and a type checker, a linter, tests that are fast and independent, and what each tool can and cannot prove.*

**6. What is a fixture in pytest, and when do you use `conftest.py`?**

*Think of setup and teardown with `yield`, scopes, `tmp_path`, and sharing fixtures between files.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 164 | Write pytest tests for a transformation. | [Interview question 2](#answers-interview-questions), [Theory, parts 2 to 4](#2-pytest-how-it-finds-tests-and-what-it-prints), [Practice, steps 1 and 2](#1-run-the-new-tests-and-read-the-output-2-min) |
| DE 312 | Unit, integration and data tests for a pipeline: what each is, and how you use them. | [Interview questions 1 and 3](#answers-interview-questions), [Theory, parts 1 and 6](#1-a-test-is-a-small-program-that-checks-another-program), [Practice, step 4](#4-a-data-test-on-the-lake-2-min) |
| ML 66 | Write tests and edge cases for your own code. | [Interview question 4](#answers-interview-questions), [Theory, parts 5 and 8](#5-the-strange-inputs-and-what-they-found), [Practice, step 3](#3-break-the-pipeline-on-purpose-and-watch-a-test-go-red-3-min) |
| ML 467 | Clean, typed, tested Python. | [Interview question 5](#answers-interview-questions), [Theory, parts 7 and 8](#7-type-hints-notes-that-python-does-not-check), [Practice, step 5](#5-type-hints-and-the-whole-suite-1-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 084 | [Test the pipeline](phase-08-python-pipelines/084-test-the-pipeline.md) | Build | 6/10 | 9/10 | 2027-02-24 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers (put the next free number in the first column):

```
| N | 084 · Test the pipeline | Tests of the orders pipeline: 37 new (18 functions) plus the 26 of 081; 10 of the new ones failed on 081's module (5 gaps), all 63 pass after the fixes | 0.11 s for the 37 new tests, 0.15 s for all 63 (median of 7 runs); one pipeline run 7.9 ms | one run with 081's module: 7.6 ms (the new checks cost about 5%) | uv run pytest -q tests/test_pipelines_orders_edge_cases.py tests/test_pipelines_orders_pipeline.py |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list (it is in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 084: Test the pipeline"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'A small pipeline: read, check, write', theory part 6. Every row read must come out either good or rejected: 347 + 11 = 358. If the log says 340 + 11 = 351 for 358 rows in, seven rows disappeared inside the pipeline, which is a bug. This page turns that rule into a test: rows in = good + rejected, counted in the files.
*Why not the others:* A: the counts adding up is exactly what the log line is for. C: the pipeline of that page never removes rows silently; a removed row would be rejected and counted. D: blank lines are skipped by the csv reader and never counted as rows in.

**2. B.** Taught in 'A small pipeline: read, check, write', theory part 5. `except Exception: pass` catches every kind of error, bugs included, and does nothing with it. The run reports success while rows vanish. Catch the narrowest exception you expect, where you know what to do with it.
*Why not the others:* A: keeping the run going is right for a bad row, which the row rules handle without exceptions; hiding bugs is never right. C: the problem is lost errors, not speed. D: `pass` is allowed anywhere a statement is.

**3. D.** Taught in 'A small pipeline: read, check, write', theory part 5. The row rules never raise; whole-file problems raise `PipelineError` (or Python's `FileNotFoundError`) and travel up to `main()`, which logs an ERROR line and returns exit code 1. Anything else is a bug: logged with its traceback and raised again. This page made a non-UTF-8 file take the first path instead of the second.
*Why not the others:* A: catching everywhere hides errors far from the place that knows what to do. B: `validate_row()` catches only the one `ValueError` of each check that needs it. C: the expected failures are caught and turned into a clear line and exit code.

**4. D.** Taught in 'A small pipeline: read, check, write', theory part 4. `drop_day()` reads the day from the name `orders_YYYY-MM-DD.csv`; without it the rule "the purchase time is on the file's day" cannot be checked, so the run stops with `PipelineError`.
*Why not the others:* A: the clock says when the run happens, not which day the file is for (a late file would be checked against the wrong day). B and C: taking the day from the data would let a wrong file check itself.

**5. C.** Taught in 'The eval harness and the gate', theory part 3. A regression is something that worked and stops working after a change; a regression test runs again after every change to catch it. All tests of this page become regression tests from now on: once a gap is fixed, its test keeps it fixed.
*Why not the others:* A: the word comes from "going back", not from regression lines. B: a regression test runs after every change, again and again. D: it is automatic; that is why it can run after every change.

**6. C.** Taught in 'The eval harness and the gate', theory part 8. Test your code with fakes, not the model: a fake model server answers with fixed text, so the tests are fast and always give the same result. This page uses the same idea: tiny made-up Olist files instead of the real ones.
*Why not the others:* A: tests against the real model are slow, need a graphics card and accept wrong code. B: the harness had 25 tests. D: repeating is how you measure noise in the scores, not how you test the code.

**7. D.** Taught in 'Keys and normal forms', theory part 3. (`order_id`, `order_item_id`) names one item: the order alone has several items, and the item number alone is 1, 2, 3 in every order. This is the key that the new reason `duplicate_key` of this page checks.
*Why not the others:* A and B: each alone repeats across rows. C: it names one row too, but it has a column to spare (price), so it is a superkey, not a candidate key.

**8. C.** Taught in 'Drill: two numbers that add up', theory part 3. Red: a test written first, failing; green: code that makes it pass; refactor: tidy the code while the tests keep it safe. This page did it at the scale of a module: 19 red tests, then the changes, then 63 green.
*Why not the others:* A, B and D: "red" is the colour test tools use for a failing test, nothing else.

**9. A.** Taught in 'Meet the data: load the shop into Postgres', practice step 4. The loader's tests write tiny files into a temporary folder and check the rules of the code (columns, order of the foreign keys, the `.env` file, a dangerous ZIP refused), so they need nothing outside. The tests of this page work the same way, in `tmp_path`.
*Why not the others:* B: starting a database for each test is what they avoid. C: they check real behaviour, not only the import. D: they always run; tests that need the database are the ones skipped when it is not there.

**10. A.** Taught in 'A small pipeline: read, check, write', theory part 7. `Decimal` stores 149.50 exactly, so 149.50 + 8.30 is exactly 157.80. A `float` stores the nearest binary fraction, so sums of money drift: 0.1 + 0.2 = 0.30000000000000004. The data test of this page checks that every stored total is exactly price + freight.
*Why not the others:* B: `Decimal` is slower than `float`; it is chosen for exactness. C: a `float` holds 157.8, only not exactly. D: the csv module returns text; the pipeline turns it into `Decimal` itself.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Theory part 2. pytest looks in `tests/`, opens the files named `test_*.py` (or `*_test.py`) and runs the functions named `test_...`: in our new file, 18 functions, run as 37 tests. A function with another name is never run, however many asserts it has.
*Why not the others:* B: only names that start with `test_` count. C: there is no such list; the names are the registration. D: a test without `assert` still runs (and passes if nothing raises).

**2. B.** Theory part 4. `parametrize` makes one test per input, with its id in square brackets, such as `[2018-8-1 0:2:17]`. Before the fixes, exactly two of the eight failed, and the summary named those two.
*Why not the others:* A: that is what a loop inside one test does, and why parametrize is better. C: the inputs are fixed, so every run checks the same cases. D: all inputs run.

**3. B.** Theory part 3. `tmp_path` is a fixture of pytest: a new, empty folder for each test. The tests stay independent, can run in any order or alone, and never change `data/`.
*Why not the others:* A: the real lake must never receive test data. C: the files are real files on disk, in `/tmp`. D: a shared folder is exactly what makes tests depend on each other.

**4. C.** Theory part 3. Code before `yield` is the setup, code after it the teardown, which runs when the test ends whether it passed or failed. Without it, `main()`'s log handlers would stay connected and every later test would write into the first test's log file.
*Why not the others:* A: before the test runs the code before `yield`. B: teardown runs after a failure too; that is its point. D: pytest runs the rest of the fixture after the test.

**5. D.** Theory part 5. The BOM is three bytes, EF BB BF, read as the character `\ufeff` at the start of the first column's name, so the header no longer matched. `utf-8-sig` reads UTF-8 and drops a BOM if there is one; a file without one is read exactly as before.
*Why not the others:* A: the file had 20 rows. B: a BOM is allowed and common (Excel, Notepad); a pipeline should accept it. C: the values were fine; only the header was misread.

**6. D.** Theory part 5. `strptime` reads `2018-8-1 0:2:17` (and two spaces in the middle) as a valid time. The new check first asks for the exact shape with a regular expression, then lets `strptime` check that the day and hour exist. Our first version compared with `strftime` and made a run 18% slower; the pattern costs much less.
*Why not the others:* A: the value may be the right moment, but the lake would hold two ways of writing a time, and the rule says how it must be written. B and C: the rule did check the time, through `strptime`, which was too lenient.

**7. A.** Theory part 5. The value passed every rule, then `quantize` (the rounding to cents) raised `decimal.InvalidOperation`, an unexpected error that stops the whole run. Now `too_large:price` rejects it as one bad row. The limit is what the shop's own database can store, so no real price can break it (the dearest is 6,735.00).
*Why not the others:* B: it was never stored; the run crashed before writing. C: the price was positive. D: the file was not refused; the program crashed.

**8. A.** Theory part 6 and practice step 4. The second run appended all 347 rows again. Every test made its own empty lake, so none saw it; `check-output` read the real lake and found 347 repeated keys, first on line 349. That is why a pipeline needs data tests on its output, not only tests of its code.
*Why not the others:* B: twice the rows means twice the revenue in every report, Sam's March problem. C: each row on its own is valid; the problem is between runs. D: a type checker reads the code, not the data.

**9. B.** Theory part 7. Python does not enforce type hints: the call runs and fails inside, at `path.name`, with a message about a `str`. A type checker reads the code without running it and reports `Argument 1 to "drop_day" has incompatible type "str"; expected "Path"`.
*Why not the others:* A: Python never checks hints by itself. C: nothing is converted. D: it does not work: the function needs a `Path`, and the text has no `.name`.

**10. C.** Theory part 8 and practice step 3. Breaking the code on purpose and watching which tests fail is mutation testing. The old tests could not notice because none had a repeated row; the new ones did. A rule that no test breaks when it is removed is a rule nobody protects.
*Why not the others:* A: the old tests check other rules and are still needed. B: the change broke a real rule; three tests proved it. D: the order does not matter; each test is independent.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you test a data pipeline?

- **Three layers.** **Unit tests** for each step (parsing, each rule, the transform) on tiny inputs; **integration tests** for a whole run, from input files through the real entry point to the output files; **data tests** (data quality checks) on the real output after every run in production.
- **Tiny, made-up inputs, in a temporary folder.** No real data, no network, no database in the unit tests: they must run in a fraction of a second. Ours: 63 tests in 0.15 s. Use fakes for the outside world (an API, a model).
- **The edge cases of data**, written down and tested: empty file, header only, repeated rows (exact and by key), wrong date formats, huge and negative numbers, other encodings and a BOM, line ends, extra or renamed columns, blank lines. Our 37 new tests found five real gaps, among them a repeated row stored twice and a huge price that crashed the run.
- **File rules as well as row rules**: an empty file, a changed header, too many rejected rows must stop the run and write nothing; test that nothing was written.
- **Reconciliation**: rows in = good + rejected; sums before and after match.
- **Data tests on the output**: unique keys, no empty values, accepted values, non-negative amounts, totals that add up, freshness (the newest data is from yesterday). They run after every load (dbt tests, Great Expectations, or a function like our `check_output()`), and a failure alerts someone. They catch what tests of the code cannot, such as a second run that appended everything again.
- **Idempotency test**: run twice, compare with one run (the subject of 'Idempotency: safe to run twice').
- **In CI** (continuous integration: a server that runs the checks on every change before it is merged): unit and integration tests on every change; data tests in the pipeline itself.

#### 2. Write pytest tests for a transformation function.

Say what the function promises, then test the promises one by one. For a function that cleans one order row:

```python
import pytest

from orbit.pipelines.orders_pipeline import transform

ROW = {
    "order_id": "a" * 32,
    "order_item_id": "1",
    "customer_id": "c" * 32,
    "order_status": " Delivered ",
    "order_purchase_timestamp": "2018-08-01 10:00:00",
    "product_id": "p" * 32,
    "seller_id": "s" * 32,
    "price": "149.5",
    "freight_value": "8.30",
}


def test_status_is_trimmed_and_lowercased():
    assert transform(ROW, "f.csv")["order_status"] == "delivered"


@pytest.mark.parametrize(
    ("price", "expected"), [("149.5", "149.50"), ("0", "0.00"), (" 10 ", "10.00")]
)
def test_price_has_two_decimals(price, expected):
    assert transform({**ROW, "price": price}, "f.csv")["price"] == expected


def test_total_is_exact():
    assert transform(ROW, "f.csv")["item_total"] == "157.80"  # Decimal, not float


def test_input_row_is_not_changed():
    before = dict(ROW)
    transform(ROW, "f.csv")
    assert ROW == before
```

Points to say: one behaviour per test, named for it; `parametrize` for the many values; the edge cases (zero, spaces, the largest value, missing fields if the function must handle them); that the input is not changed in place; fixtures (`tmp_path`, or your own) when the function reads or writes files; no real data; the test runs in milliseconds; and show it red once.

#### 3. What is a data test, and where would you run it?

- A **data test** is a rule about the data itself that must hold after a load: **unique** keys, **not null** for required columns, **accepted values** (eight statuses), **relationships** (every order's customer exists), ranges (no negative price), totals that add up (rows in = good + rejected; item total = price + freight), **freshness** and **volume** (yesterday's file had 358 rows, today's 12: suspicious).
- **Where**: inside the pipeline, after each load and before others read the data; in dbt (`unique`, `not_null`, `accepted_values`, `relationships` and your own SQL tests), in Great Expectations, or in your own function. Ours: `check_output()`, and `check-output` as a command that returns exit code 1, so a scheduler can stop the next step and alert.
- **What happens on failure**: stop what depends on the data (do not publish the report), alert a person, and keep the bad batch aside. A **blocking** check stops the pipeline; a **warning** check only alerts, for rules where a failure is suspicious but possible.
- **Why both kinds**: unit tests check code on made-up data; data tests check real data with whatever code ran. Our second run on the same drop passed every unit test and failed the data test with 347 repeated keys.

#### 4. Write tests and edge cases for your code.

- First **say the edge cases out loud**, as a list, before writing code: empty input, one element, repeated values, negative numbers and zero, the largest value, the wrong type or format, and the cases at the border of each rule (exactly 10% rejected: allowed or not?).
- **Write the tests first** (TDD): see them fail, then write the code. On this page: 19 red, of which 10 showed real gaps.
- **One test per behaviour, named for it**, with `parametrize` for the many inputs of one rule.
- **Check that the tests are good**: break the code on purpose (**mutation testing**). When we disabled the duplicate check, the 26 old tests all passed and 3 new ones failed.
- **Compare with a slow, clearly right version** on many small random inputs when the code is clever (the brute force of 'Drill: two numbers that add up'; **property-based testing** with Hypothesis does it automatically).
- **Read a failure before fixing**: one of our tests was itself wrong.

#### 5. What does clean, typed, tested Python look like?

- **Small functions with one job and clear names**: `extract`, `validate_row`, `transform`, `check_file`, `run`. Each can be tested alone. Pure functions (same input, same output, no files touched) where possible: `validate_row()` returns reasons and never raises.
- **Type hints** on every function's inputs and output (`def drop_day(path: Path) -> date`), and on empty containers (`reasons: Counter[str] = Counter()`). Python does not check them; a **type checker** (mypy, pyright) does, without running the code, ideally in CI (the checks a server runs on every change). mypy found three things in our module and a wrong call in a test script.
- **Data classes** for results (`RunResult`) instead of loose tuples or dictionaries.
- **A linter and a formatter** (ruff) so style is not discussed in reviews.
- **Tests**: fast, independent, deterministic, one reason to fail, named for the behaviour; unit tests for the logic, a few integration tests for the whole path.
- **Errors handled on purpose**: narrow `except`, your own exception class, no swallowed errors; logging instead of print.
- **Docstrings** that say what goes in and what comes out.
- What each tool proves: types prove the kinds of values on every line; tests prove the values on the inputs you chose; neither proves the data is right, which is what data tests are for.

#### 6. What is a fixture in pytest, and when do you use `conftest.py`?

- A **fixture** is a function marked `@pytest.fixture` that prepares something tests need: a folder, a file, a fake server, a database connection. A test asks for it by naming it as a parameter; pytest calls it first. Fixtures can use other fixtures.
- **`yield` fixtures** do setup before the `yield` and teardown after it, which runs even when the test failed: closing a connection, removing log handlers.
- **Scope**: `function` (default: a fresh one per test), `class`, `module`, `package`, `session` (once per run, for something slow and read-only).
- **Built-ins** worth knowing: `tmp_path` (a new folder per test), `monkeypatch` (change an environment variable or an attribute for one test, undone afterwards), `capsys` and `caplog` (read what was printed or logged).
- **Factory fixtures** return a function, so each test chooses the details: our `write_drop` writes a drop with the rows, header, encoding and line end the test wants.
- **`conftest.py`**: fixtures there are available to every test file in its folder and below, without import. Use it when two or more files need the same fixture; keep it small, because every test in that folder sees it.

---

<!-- nav:start -->
**Previous:** [083 · Files bigger than memory](083-files-bigger-than-memory.md) · **Next:** [085 · Idempotency: safe to run twice](085-idempotency-safe-to-run-twice.md) · [Phase 08: The first pipeline](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 8 iterations)
<!-- nav:end -->
