# 166 · A scheduler from scratch

`DE` · `Scratch` · [Phase 15: Pipelines on a schedule](README.md) · 30 minutes

**Goal:** see why cron cannot run Orbit's pipelines in the right order, then build the small program that can. Write Orbit's nightly job as six tasks and the arrows between them, a DAG. Write the three ideas of every scheduler yourself: a valid order of the tasks (Kahn's algorithm), the check that refuses a loop of tasks that wait for each other (a depth-first walk with three colors), and a run that skips only what depends on a broken task. Check your scheduler against Python's own `graphlib` (the same order, the same cycle, on 400 random graphs) and against Airflow, the scheduler of the next pages. Then let it run the real steps of `pipelines/nightly.sh` on three nights, one of them with a broken file of taxi rides, and see the orders report written anyway, where the script wrote none.

**You will learn:** what cron can and cannot say about a job ("at 03:15", never "after the orders are loaded"), shown on a late night; what a task, a dependency, upstream and downstream, a parent, a child, a root and a leaf are; what a DAG (directed acyclic graph) is, word by word; what a topological order is, and why our six steps have exactly 6 valid orders out of 720; Kahn's algorithm, traced step by step on the nightly job, and its cost O(V + E), read out loud and measured up to a million tasks; what a cycle is, the two ways to find one (tasks left over after Kahn, and a depth-first walk with three colors), and why two colors are not enough; the layers of tasks that can run at the same time, and the longest chain that decides how long a night takes, measured with two workers; what a scheduler does when a task fails (the statuses success, failed and upstream_failed, the names Airflow uses), measured on real nights against `nightly.sh`; where Airflow agrees with our scheduler and where it differs; what an orchestrator adds beyond this; and the answers to "implement a topological sort", "write a simple DAG executor" and LeetCode's *Course Schedule*.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The nightly job:** [`pipelines/nightly.sh`](../../pipelines/nightly.sh), the shell script (a file of terminal commands) of 'Run it every night: cron'. For one **logical date** (the day of data a run is for) it runs six steps in one fixed line: `pickup` (the partner's complete files from the landing folder to the drop folder), `expect` (is the day's file there?), `orders` (load the file into the lake, our folder of data files), `rides` (load a new month of taxi rides, if one came), `check` (the data test over the orders in the lake) and `report` (the day's orders and revenue). Each step is a program that ends with an **exit code**, the number a program gives back when it ends: 0 = it worked.
- **cron:** the program that starts commands at fixed times, from lines such as `0 5 * * *` ("at 05:00 every day") ('Run it every night: cron').
- **Idempotent:** a job is idempotent when running it twice leaves the same result as running it once ('Idempotency: safe to run twice').
- **Queue, stack, breadth-first, depth-first:** a **queue** is first in, first out, like a line at a checkout (`collections.deque`, with `append()` at the back and `popleft()` from the front); a **stack** is last in, first out, like a pile of plates; a **breadth-first** walk visits the nearest things first, with a queue; a **depth-first** walk goes as deep as it can first, with a stack or with recursion (a function that calls itself) ('Drill: trees level by level').
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers ('Test the pipeline').

> **From Olu, engineer on call:** Last week a month of taxi rides came with the wrong columns. The nightly job stopped at the rides step, and the morning's orders report was missing, although the report never uses the rides. And when Maya asked me to start her new job "after the orders are loaded", all I could do was guess an hour for cron. I want a program that knows which step needs which, starts each one as soon as what it needs is done, and when one step breaks, holds back only the steps that depend on it.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill three gaps, run the nightly job through your scheduler, run the lab | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'Run it every night: cron', whose nightly job this page turns into a picture of tasks and arrows; one from 'Idempotency: safe to run twice' (why a scheduler may run a step again); three from 'Drill: trees level by level' (the queue, the recursion limit and the memory of the two walks, which return in this page's algorithms); one from 'Drill: ancestors and trees as text' (a stack of your own); and one from 'Test the pipeline' (one test, many inputs, the way this page's tests check 300 random graphs). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 166` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: an **exit code** is the number a program gives back when it ends (0 = it worked); the **lake** is our folder of data files; a **queue** is first in, first out; a **stack** is last in, first out.

**1.** *(review: 'Run it every night: cron')* `nightly.sh` runs in strict mode (`set -e`: stop at the first command that fails) and runs each step through a function called inside an `if`. The report step is a shell function too, and every command in it ends with `|| return` ("or else leave the function with this failure"). Why?

- A. To make the report faster
- B. Because `return` writes the report to the lake
- C. Because inside a function called in an `if`, bash switches `set -e` off: without `|| return`, a failing command in the report would be ignored and the step would count as a success
- D. Because cron cannot run shell functions

**Your answer:**

**2.** *(review: 'Run it every night: cron')* The script writes an empty file `_SUCCESS` into the day's folder of the lake after its last step. What is it for?

- A. It holds the number of orders loaded, for the report
- B. It locks the folder, so that no other program can write into it
- C. It answers "is this day completely done?" cheaply: later runs of the script stop at once when it exists, and a later job can check it before reading the day
- D. It tells cron to send an e-mail

**Your answer:**

**3.** *(review: 'Run it every night: cron')* The step `expect` ends with exit code 3. What does that mean in the nightly job?

- A. The orders file was loaded, with 3 broken rows
- B. Another run holds the run lock
- C. The day is already done
- D. The logical date's file has not arrived in the drop folder; the script stops there and ends with code 3

**Your answer:**

**4.** *(review: 'Run it every night: cron')* That page listed what cron does not do. For "no dependencies between jobs" (a second job that must start after the lake is done), what cheap help did it build, and what did it name as the real fix?

- A. A second crontab line one hour later; the real fix is a faster server
- B. The `_SUCCESS` marker that a later job can check; the real fix is a graph of tasks and arrows, run in the right order
- C. The run lock; the real fix is a bigger lock
- D. Nothing; dependencies cannot be fixed

**Your answer:**

**5.** *(review: 'Idempotency: safe to run twice')* Why must every scheduled job be idempotent (safe to run twice)?

- A. Because cron refuses jobs that are not
- B. Because it makes the job faster
- C. Because a job that is idempotent never fails
- D. Because a job is run again far more often than planned: after a crash, when a scheduler retries it, when old days are reloaded (a backfill), or when the input comes twice; if a second run changes the data, every one of these normal events corrupts it

**Your answer:**

**6.** *(review: 'Drill: trees level by level')* A breadth-first walk of a tree with a queue must return one list per level, `[[3], [9, 20], [15, 7]]`. What separates the levels?

- A. At the start of each level, read the length of the queue once and take exactly that many nodes: at that moment the queue holds exactly the nodes of this level
- B. A second queue for every level
- C. Sorting the queue after every node
- D. Each node stores its level number, and the walk sorts by it at the end

**Your answer:**

**7.** *(review: 'Drill: trees level by level')* The recursive `max_depth()` handled a one-line tree of 996 nodes. What happened on a chain of 100,000 nodes, and what answered it?

- A. It took 100 times longer but answered
- B. It raised `RecursionError` (Python allows about 1,000 calls waiting at once by default), while the loop with a queue answered in 17.6 ms
- C. It ran out of memory and crashed the server
- D. It answered 1,000, the limit, instead of 100,000

**Your answer:**

**8.** *(review: 'Drill: trees level by level')* On the full tree of 1,048,575 nodes, what was waiting in memory at once for each walk?

- A. Breadth-first: 524,288 nodes in the queue (the widest level); depth-first: 20 nodes on the stack (the height)
- B. Both: all 1,048,575 nodes
- C. Breadth-first: 20 nodes; depth-first: 524,288 nodes
- D. Both: 20 nodes

**Your answer:**

**9.** *(review: 'Drill: ancestors and trees as text')* `serialize_iterative()` writes a tree in preorder (a node, then its left subtree, then its right) with a list used as a stack. Why does it push the right child **before** the left child?

- A. A stack gives back the last thing put on first, so the left child, pushed second, comes off first, as preorder wants
- B. Because right children are always smaller
- C. To use less memory
- D. The order of the two pushes does not matter

**Your answer:**

**10.** *(review: 'Test the pipeline')* What does `@pytest.mark.parametrize` do?

- A. It runs a test in parallel on several processor cores
- B. It writes a test once with a list of inputs; pytest runs it once per input and reports each run as a test of its own, so one failing input does not hide the others
- C. It picks one input at random each time the tests run
- D. It skips a test when an input is missing

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What cron cannot say, tasks and arrows, a valid order and the algorithm that finds one, loops and how to catch them, what can run at the same time, what to do when a task fails, the comparison with `graphlib` and Airflow, and what a real orchestrator adds. Every new word is explained the first time it appears. Every number comes from [`scheduler_lab.py`](../../labs/166-a-scheduler-from-scratch/scheduler_lab.py) (practice step 3), run on this server; its full output is in [`results.md`](../../labs/166-a-scheduler-from-scratch/results.md).

### 1. What cron cannot say

Orbit's night has a chain in it: **the report needs the orders table, which needs last night's download.** cron (the program that starts commands at fixed times) knows only one thing about a job: the time on the clock. Suppose each step had its own crontab line, spaced out by guesses. A made-up night, on the shop's clock:

| Time | What cron starts | What happens on a night when the partner's file is late |
|---|---|---|
| 02:00 | `pickup` and `expect` | the file is not there yet: `expect` fails with exit code 3 |
| 02:40 | (nothing) | the partner's file lands |
| 03:00 | `orders` | nothing was picked up, so there is no file to load: it fails too |
| 03:30 | `report` | it reports the day from a lake that has no orders for it |

cron started every job on time and every job did the wrong thing, because "at 03:00" was never what we meant. We meant "**after** the file has been picked up". A crontab line has no way to say "after".

'Run it every night: cron' found two ways around this, and both have a price:

- **Wider gaps between the lines.** The report at 06:00 instead of 03:30. The night gets longer, and a late enough file still breaks it.
- **One script that runs everything in one line**, `nightly.sh`. The order is right, because the script waits for each step to finish. But the line is written by hand; nothing runs at the same time, even steps that do not need each other; and the first failure stops everything after it. That is Olu's night: a broken month of rides stopped `check` and `report`, which never read the rides. We measured it (part 7): with the same broken file, `nightly.sh` ended with exit code 1 at the rides step and wrote no report. And a job of another team ("start after the orders are loaded") can only check the `_SUCCESS` marker (the empty file the script writes when a day is done) at a guessed hour.

What we want instead: write down, for each step, **what it needs**, and let a program work out when each one may start. Think of cooking a dinner. The recipe does not say "chop the onions at 18:00, fry them at 18:10". It says "fry the onions **after** chopping them", and anything that needs nothing else, such as putting the rice on, can happen while you chop. A **scheduler** is a program that starts jobs at the right time and in the right order. This page builds the "right order" half by hand.

### 2. Tasks and arrows: the DAG

A **task** is one step of work: `pickup`, `orders`, `report`. A **dependency** says that one task needs another: "`expect` needs `pickup`" means `expect` may start only after `pickup` has finished well. Draw each task as a box and each dependency as an arrow from the task that is needed to the task that needs it:

```
pickup ───> expect ───> orders ───> check ───> report

rides
```

Words for the picture:

- **Upstream / downstream.** `pickup` is **upstream** of `expect` (the arrow leaves it); `expect` is **downstream** of `pickup`. Water flows downstream: so does the data.
- **Parent / child.** A task's **parents** are the tasks right before it, the ones it needs directly; its **children** are the tasks right after it. `orders` has one parent, `expect`, and one child, `check`.
- **Ancestors / descendants.** All the tasks upstream of a task, near or far, are its **ancestors**; all the tasks downstream are its **descendants**. The descendants of `expect` are `orders`, `check` and `report`. (The same words as in the trees of 'Drill: ancestors and trees as text'; here a task may have several parents, so this is not a tree.)
- **Root / leaf.** A **root** needs nothing (`pickup`, `rides`); a **leaf** is needed by nothing (`report`, and `rides` too: one task can be both).
- **In-degree.** The number of arrows that point into a task: how many tasks it needs. `pickup` 0, `expect` 1.

Mathematicians call boxes and arrows a **graph**: the boxes are **nodes** (also called vertices), the arrows **edges**. Ours is a **DAG**, a **directed acyclic graph**, word by word:

- **directed**: each arrow points one way. "`expect` needs `pickup`" is not the same as "`pickup` needs `expect`";
- **acyclic**: following the arrows, you can never come back to where you started (part 5 shows why that matters);
- **graph**: boxes and arrows.

In Python we write a DAG as a dictionary from each task to the list of tasks it needs. This is our nightly job, `NIGHTLY` in [`scheduler.py`](../../src/scratch/systems/scheduler.py):

```python
NIGHTLY = {
    "pickup": [],  # the partner's complete files: landing folder -> drop folder
    "expect": ["pickup"],  # the day's file must be among them
    "orders": ["expect"],  # load that file into the lake
    "rides": [],  # load a new month of taxi rides, if one came
    "check": ["orders"],  # the data test over the orders in the lake
    "report": ["check"],  # the day's orders and revenue, from the checked lake
}
```

It is the same shape that Python's standard library takes: `graphlib.TopologicalSorter(NIGHTLY)` (`graphlib` is a module that comes with Python, 3.9 and later, and works out the order of a graph). Notice what the script hid: `rides` needs **none** of the orders steps. The script ran it fourth only because someone had to write the steps in some line.

### 3. A valid order: the topological sort

A **topological order** is a list of all the tasks in which every task comes after every task it needs. Finding one is called a **topological sort**. Getting dressed is the everyday example: socks before shoes, a shirt before a jacket, but socks and shirt in either order. A DAG usually has many valid orders.

How many does the nightly job have? The lab tried every ordering of the six tasks, 6 × 5 × 4 × 3 × 2 × 1 = 720 of them, and kept those in which every arrow points forward: **6**. The five orders steps must keep their line, and `rides` can go into any of the 6 places around them:

```
rides -> pickup -> expect -> orders -> check -> report
pickup -> rides -> expect -> orders -> check -> report
pickup -> expect -> rides -> orders -> check -> report
pickup -> expect -> orders -> rides -> check -> report      (the line nightly.sh uses)
pickup -> expect -> orders -> check -> rides -> report
pickup -> expect -> orders -> check -> report -> rides
```

All six are right. A scheduler needs to find one, fast, for any DAG.

### 4. Kahn's algorithm, step by step

Arthur Kahn published the classic method in 1962 (*Topological sorting of large networks*, Communications of the ACM). The idea fits in one sentence: **a task may go when it waits for nobody, and every time a task goes, its children each have one wait fewer.**

1. Count, for every task, how many parents it still waits for: its in-degree.
2. Put every task that waits for nobody into a **queue** (first in, first out).
3. Take the task at the front of the queue and place it at the end of the order.
4. For each of its children, take 1 off the count. A child whose count reaches 0 joins the back of the queue.
5. Repeat steps 3 and 4 until the queue is empty.

Traced on `NIGHTLY` (the counts are written as task:count):

| Step | Take | Order so far | Counts that change | Queue after |
|---|---|---|---|---|
| start | | | pickup:0 expect:1 orders:1 rides:0 check:1 report:1 | pickup, rides |
| 1 | pickup | pickup | expect 1 → 0: joins | rides, expect |
| 2 | rides | pickup, rides | (no children) | expect |
| 3 | expect | ..., expect | orders 1 → 0: joins | orders |
| 4 | orders | ..., orders | check 1 → 0: joins | check |
| 5 | check | ..., check | report 1 → 0: joins | report |
| 6 | report | pickup, rides, expect, orders, check, report | | (empty) |

Six tasks placed out of six: a valid order, the second line of part 3. The code, from [`scheduler.py`](../../src/scratch/systems/scheduler.py):

```python
def topological_order(deps):
    tasks, parents, children = build_graph(deps)
    waiting = {task: len(parents[task]) for task in tasks}  # step 1: the in-degree
    ready = deque(task for task in tasks if waiting[task] == 0)  # step 2
    order = []
    while ready:
        task = ready.popleft()  # step 3: the task that became ready first
        order.append(task)
        for child in children[task]:  # step 4
            waiting[child] -= 1
            if waiting[child] == 0:
                ready.append(child)
    if len(order) < len(tasks):  # part 5: some tasks waited forever
        raise CycleError(find_cycle(deps) or [])
    return order
```

`build_graph()` turns the dictionary of needs into the list of tasks, the parents of each task and its children (the same arrows seen from the other end). `deque` is used because `popleft()` takes the front item in one step, while a list's `pop(0)` moves every other item one place ('Drill: trees level by level').

**What it costs: O(V + E).** Read it out loud as "big O of V plus E": the work grows with the number of tasks, **V** (for vertices), plus the number of arrows, **E** (for edges). Each task enters the queue once and leaves it once; each arrow is looked at once, when its parent is placed. Worked example: the nightly job has V = 6 and E = 4 (pickup→expect, expect→orders, orders→check, check→report), so about 10 small steps. Measured on random DAGs (lab part 3, median of 5 runs, each task needing up to 3 earlier ones):

| Tasks (V) | Arrows (E) | Ours: an order | Ours: the cycle check | `graphlib` | The same order as `graphlib` |
|---|---|---|---|---|---|
| 10,000 | 29,970 | 28.9 ms | 30.8 ms | 29.4 ms | yes |
| 100,000 | 299,972 | 487.6 ms | 511.8 ms | 565.8 ms | yes |
| 1,000,000 | 2,999,957 | 9,779.6 ms | 9,689.3 ms | 10,535.0 ms | yes |

A real company has hundreds or thousands of tasks, not millions: 1,000 tasks took 1.9 ms (part 8). In a third run `graphlib` was the faster one at 100,000 tasks (478.6 ms against 489.0 ms): the two are equal within the noise of a shared server. Ten times more tasks cost 17 to 23 times more time across our runs, not 10, and `graphlib` grew the same way, so the cause is not our algorithm: Python's dictionaries get slower per item as they grow, the effect 'How fast is your code?' measured on a set. `graphlib` is written in Python too, with the same algorithm, which is why the two are so close.

**Ties.** At the start both `pickup` and `rides` are ready. First come, first served: they go in the order they were written. `graphlib` breaks ties the same way, so on all 300 random DAGs of our tests our order was **exactly** `graphlib`'s (part 8).

### 5. Cycles, and how to catch one

A **cycle** is a loop of arrows: A needs B, B needs C, C needs A. No task of a cycle can ever start, because each one waits for another one of them, forever. It is a deadlock, like two people at a door each saying "after you".

How does one sneak in? Suppose Maya wants the `orders` step to compare the day's revenue with the report, and adds "`orders` needs `report`". But `report` needs `check`, which needs `orders`: `orders → check → report → orders`. There is no valid order any more. (Comparing with **last night's** report would be fine: that is a different run, already finished. A dependency on the past is not a loop inside one night.)

**Way 1: what Kahn's algorithm leaves behind.** Run it on the broken job: counts pickup:0 expect:1 orders:**2** rides:0 check:1 report:1. `pickup` goes, then `rides`, then `expect`, which takes `orders` from 2 to 1. The queue is empty, and only 3 of 6 tasks were placed: `orders`, `check` and `report` each still wait for one of the others. So: **fewer tasks placed than tasks means a cycle.** This tells you that there is a cycle, but not which tasks form it (a task downstream of a cycle is left over too, without being part of it).

**Way 2: a depth-first walk with three colors**, which names the loop. Walk along the arrows, from each task to its children, as deep as you can, and give every task one of three colors:

- **new** (white): not seen yet;
- **on the path** (gray): the walk went through it and has not come back: we are "inside" it;
- **done** (black): it and everything downstream of it have been looked at, and no loop was found there.

If the walk reaches a task that is **on the path**, the arrows have led back to where we already are: a cycle. On the broken job, starting at `pickup`: path `pickup`, then `expect`, `orders`, `check`, `report`; the child of `report` is `orders`, which is gray, on the path. The cycle is the path from `orders` to here, and back: **`orders → check → report → orders`**, exactly what the lab printed, from our code and from `graphlib`.

**Why two colors are not enough.** Take a diamond: `d` needs `b` and `c`, and both need `a`. Walk from `a`: `a → b → d`; `d` has no children, so it is done; back to `b`, done; back to `a`, then `a → c → d`. `d` was seen already. With only "seen / not seen", that looks like a loop, but it is not: two arrows into one task are allowed. The third color says the difference: `d` is **done**, not on the current path, so it is skipped. Only a gray task closes a loop.

The walk keeps its own stack (a list called `path`) instead of calling itself. A recursive version would stop at Python's limit of about 1,000 waiting calls ('Drill: trees level by level' hit it at 996 nodes); our tests run the walk on a chain of 100,000 tasks, and on the same chain closed into one loop of 100,000. Airflow's own check, the function `detect_cycle` in Airflow 3.4.1, is this algorithm, written as a loop for the same reason (its comment: "Python's stack depth limit is easily reached by a graph with long chains"). Both ways cost O(V + E).

**The interview version: *Course Schedule*.** LeetCode 207 gives `numCourses` and pairs `[a, b]` meaning "to take course `a`, first take course `b`", and asks whether every course can be finished. The courses are tasks, the pairs are arrows `b → a`, and the answer is "yes" exactly when there is no cycle: `[[1, 0]]` can be finished, `[[1, 0], [0, 1]]` cannot (each course waits for the other). Kahn's algorithm answers it by counting the courses placed; the three-color walk by looking for a gray task. Its sister problem, *Course Schedule II* (210), asks for the order itself: the topological order.

### 6. Layers: what can run at the same time

Kahn's algorithm can also be run in **rounds**: take every task that is ready **now**, as one group, then everything they released, as the next group. Each group is a **layer** (also called a generation): the tasks in it need nothing from each other, so they can all run at the same time once the layers before them are done. It is the trick of 'Drill: trees level by level' again: the tasks of one round are exactly the ones waiting when the round starts. For the nightly job:

```
layer 0: pickup, rides
layer 1: expect
layer 2: orders
layer 3: check
layer 4: report
```

A **worker** is something that runs one task at a time (here, a thread of the program). With one worker, the night takes the sum of all the steps. With enough workers, it takes the time of the **longest chain** of arrows, measured in seconds of work: the **critical path**. Nothing can make the night shorter than that, because each task of that chain must wait for the one before it. Measured with made-up steps that pause for a known time (lab part 4: pickup 0.2 s, expect 0.1, orders 0.5, rides 0.6, check 0.1, report 0.2):

| Workers | The night took (median of 3) | Why |
|---|---|---|
| 1 | 1.703 s | the sum of all six: 1.7 s |
| 2 | 1.102 s | the longest chain, pickup → expect → orders → check → report: 0.2 + 0.1 + 0.5 + 0.1 + 0.2 = 1.1 s; `rides` (0.6 s) runs beside it |

A third worker would not help: there is never a third task ready. Adding workers helps only as far as the DAG is wide.

### 7. Running the tasks, and what to do when one fails

The run loop is Kahn's algorithm with workers in the middle: start ready tasks while a worker is free, wait until one finishes, and only **then** tell its children. Each task ends with one of three **statuses**, the names Airflow uses:

- **success**: its function finished without an error;
- **failed**: its function raised an error (a Python **exception**; for a command, an exit code other than 0);
- **upstream_failed**: it never started, because a task upstream of it failed. Airflow's documentation: "An upstream task failed and the Trigger Rule says we needed it."

What happens on a failure falls out of Kahn's algorithm by itself: a failed task never tells its children "one wait fewer", so their counts never reach 0, and neither do the counts of anything below them. They wait forever; the scheduler marks all of the failed task's **descendants** as `upstream_failed`. Every task that does not depend on it goes on. Airflow behaves the same with its default rule for starting a task, `all_success` ("All upstream tasks have succeeded", its documentation says); other rules, and trying a task again, belong to 'Retries, alerts and limits'.

The lab ran the **real** steps of `nightly.sh` (the same commands, in a practice folder) through our scheduler, on three nights (lab part 5):

| Night | pickup | expect | orders | rides | check | report |
|---|---|---|---|---|---|---|
| 3 August, a good night | success | success | success | success | success | success: 314 orders, 347 items, R$ 49,517.58 |
| 4 August, the file never came | success | **failed** (exit 3) | upstream_failed | success | upstream_failed | upstream_failed |
| 5 August, a month of rides with the wrong header | success | success | success | **failed** (exit 1) | success | **success**: 276 orders, R$ 42,272.07 |
| 6 August, the same broken file, under `nightly.sh` | ok | ok | ok | **failed** (exit 1) | not run | **not run** |

That last pair is Olu's ticket. The DAG says that the report does not need the rides, so the report of 5 August was written; the script stopped at the rides and the morning of 6 August had no report. A good night through our scheduler took 0.08 + 0.07 + 0.45 + 0.00 + 0.07 + 0.22 s of steps (`orders` is the longest: starting pyarrow, the library that writes Parquet files, is most of it), the same as the script's steps in 'Run it every night: cron'.

Two rules our `run()` keeps, which a real scheduler keeps too. **Check for cycles before running anything**: a night that cannot finish should not start half of its tasks. **Expect tasks to be run again**: once a scheduler retries tasks and reruns old days, every task must be idempotent ('Idempotency: safe to run twice'); ours are, which is why the lab can run the same nights again and get the same lake.

### 8. Against the references: graphlib and Airflow

Every piece of `scratch` (the course's library of ideas written by hand) is compared with the well-known tool that does the same job. Ours has two.

**`graphlib`**, from Python's standard library. On the nightly job and on 300 random DAGs, our order is exactly its `static_order()`, our layers are exactly the groups its `get_ready()` hands out, and on 100 random graphs with a cycle both refuse with the **same** cycle (its error carries the cycle as its second argument, "the first and the last node will be the same, to make it clear that it is cyclic", its documentation says; ours repeats the first task at the end in the same way). Same algorithm, same tie rule, same answers.

**Airflow** (apache-airflow 3.4.1, the scheduler of 'Airflow: the first DAG'). The tests build the same DAGs as Airflow DAGs, in memory, without starting anything of Airflow:

- **Order.** Airflow's own `topological_sort()` gave the nightly job `pickup, expect, orders, rides, check, report`: a different valid order from ours (it sorts in passes and breaks ties by the order the tasks were declared). On the nightly job and the 30 random DAGs the tests give it, its order is valid by our rules and ours respects all of its arrows. A DAG has many valid orders; two correct schedulers may pick different ones.
- **Roots and leaves.** Airflow's `dag.roots` are `pickup` and `rides`, its `dag.leaves` `report` and `rides`, as in part 2.
- **Cycles.** Airflow **accepts** the arrow `report >> orders` (`>>` is how Airflow draws an arrow) without complaint, and its `topological_sort()` even returns an order for the broken DAG. The loop is caught by `dag.check_cycle()`: "Cycle detected in Dag: nightly_cycle. Faulty task: report". Airflow runs this check on every DAG file it reads, and refuses a file that has a loop. On the 30 random DAGs it found none, and on the 20 random graphs with a loop it found one every time, as we did.
- **Speed.** Once the DAG is built, Airflow's sort of 1,000 tasks took 2.8 ms and ours 1.9 ms (5,000 tasks: 16.3 ms against 11.5 ms; median of 3). Building the Airflow DAG is the slow part: 271 ms for 1,000 tasks, and 5.9 s for 5,000 (five times the tasks, more than twenty times the time). A real DAG of Orbit has a dozen tasks.

### 9. From a scheduler to an orchestrator

Our scheduler answers "in which order?" and "what may run now?". A night needs more, and the list is the one 'Run it every night: cron' ended with:

| What a real night needs | Our scheduler | Where the course builds it |
|---|---|---|
| a clock: start the night at 02:00, in the shop's time zone | no: someone calls `run()` | 'Airflow: the first DAG' |
| a history: what ran, when, with which result | no: the result is gone when the program ends | 'Airflow: the first DAG' (a database of every run) |
| retries, alerts, limits on how much runs at once | no | 'Retries, alerts and limits' |
| runs for past days (backfill), and the days missed while the server was off | no | 'Run for a date: backfill and catchup' |
| waiting for a file, starting when another pipeline's table is ready | no | 'Passing data and waiting for events' |
| a valid order, cycles refused, failures held to their descendants, tasks side by side | **yes** | this page |

A tool that does all of that, for many pipelines and many machines, is an **orchestrator**: a scheduler that knows the jobs, their order, their retries and their history. Airflow is the one most companies use; Dagster and Prefect are its rivals ('A second opinion: Dagster and Prefect'). Inside each of them sits the small program of this page. The arrows, the order and the "wait for nobody" loop do not change; everything around them does.

### Key terms

| Term | Meaning |
|---|---|
| **Task** | One step of work in a pipeline, such as "load the day's orders" |
| **Dependency** | "B needs A": B may start only after A has finished well; drawn as an arrow A → B |
| **Upstream / downstream** | A is upstream of B when an arrow (or a chain of arrows) leads from A to B; B is then downstream of A |
| **Parent / child (of a task)** | The tasks right before it, which it needs directly / the tasks right after it, which need it directly |
| **Root / leaf (of a DAG)** | A task that needs nothing / a task that nothing needs |
| **In-degree** | The number of arrows into a task: how many tasks it needs directly |
| **DAG (directed acyclic graph)** | Tasks (nodes) joined by one-way arrows (edges), with no way to follow the arrows back to the start |
| **Topological order (topological sort)** | A list of all the tasks in which each task comes after every task it needs; finding one is a topological sort |
| **Kahn's algorithm** | Topological sort by counting: start with the tasks that need nothing, and each time a task is placed, take one off its children's counts; O(V + E) |
| **Cycle** | A loop of arrows (A needs B, B needs A); no task in it can start, so no valid order exists |
| **Three-color depth-first search** | Cycle detection: tasks are new, on the path or done; reaching a task on the path closes a cycle; a done task is not a loop |
| **Layer (generation)** | The tasks that become ready in the same round of Kahn's algorithm; they can run at the same time |
| **Critical path** | The longest chain of tasks, by time; with enough workers, the run takes this long |
| **upstream_failed** | The status of a task that did not run because a task upstream of it failed (Airflow's name) |
| **Orchestrator** | A scheduler that knows the jobs, their order, their schedule, their retries and their history, such as Airflow |

### Common mistakes

- Spacing cron lines by guesses ("orders at 03:00, the report at 03:30") and calling that a dependency. It is a hope: a late file or a slow step breaks it.
- Drawing the arrow the wrong way. In this course's dictionaries a task lists what it **needs**; the arrow points from the needed task to the one that needs it. Mixing the two directions gives a valid order of the wrong graph.
- Taking the first valid order as **the** order. The nightly job has 6; Airflow and `graphlib` pick different ones, and both are right. Never write code that depends on which one comes out.
- Detecting cycles with two colors. A diamond (two arrows into one task) then looks like a loop.
- Writing the depth-first walk with recursion and forgetting the limit: about 1,000 nested calls in Python. A chain of tasks can be longer.
- Starting the run and finding the cycle halfway, after half the night has run. Check first.
- Stopping everything at the first failure, as `nightly.sh` does, or the opposite, running a task whose input is missing. Skip exactly the descendants of the failed task.
- Expecting more workers to help without limit: the night can never be shorter than its critical path (1.1 s of the 1.7 s here).

### Read more

- Python documentation, [*graphlib: Functionality to operate with graph-like structures*](https://docs.python.org/3/library/graphlib.html): `TopologicalSorter`, `static_order()`, the loop with `get_ready()` and `done()` for running tasks side by side, and `CycleError`.
- Airflow documentation, [*Dags*](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html) (dependencies, trigger rules, `all_success`) and [*Tasks*](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/tasks.html) (the statuses of a task, `upstream_failed` among them). Both pages are for version 3.4.1, the one installed here.
- Wikipedia, [*Topological sorting*](https://en.wikipedia.org/wiki/Topological_sorting): Kahn's algorithm and the depth-first one (with "temporary" and "permanent" marks, our gray and black), with their costs.
- Arthur B. Kahn, *Topological sorting of large networks*, Communications of the ACM 5(11), 558–562, 1962: the algorithm of part 4.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card and no database are needed.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/166-a-scheduler-from-scratch/`](../../gym/166-a-scheduler-from-scratch/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/systems/scheduler.py`](../../src/scratch/systems/scheduler.py) (`src/scratch/` is the project's library of ideas built by hand; `systems/` is new: small versions of the tools under a data platform, starting with this scheduler).

### 1. Fill the three gaps (5 min)

Open [`gym/166-a-scheduler-from-scratch/task.py`](../../gym/166-a-scheduler-from-scratch/task.py). Its top explains every word: a **task**, a **dependency**, a **DAG** (tasks and one-way arrows with no loop), the **in-degree** (how many tasks a task needs), a **cycle**, `deque` (a queue that is fast at the front). `NIGHTLY`, `build_graph()` and `descendants()` are ready. Three places are marked `# YOUR CODE`:

1. **`topological_order()`**, theory part 4, step 4: a task has been placed; each of its children has one wait fewer, and a child with no wait left joins the back of the queue. Three lines.
2. **`find_cycle()`**, theory part 5: the walk meets a child. If the child is **on the path**, return the cycle (the part of the path from that child, plus the child again); if it is **new**, go deeper (color it, put it on the path, and its children on `todo`). Four lines in two places.
3. **`run()`**, theory part 7: a task failed; mark every task downstream of it as `upstream_failed`. Two lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/166-a-scheduler-from-scratch
```

Before you write anything: `293 failed, 16 passed` (a few random graphs have no arrows at all, and the good night needs none of the gaps). The tests check the nightly job's order, the diamond, the order on 200 random DAGs against **`graphlib`** (Python's own topological sort), the cycle on 100 random graphs with a loop against `graphlib`'s cycle, LeetCode's *Course Schedule*, and the three nights of the run. When you see `309 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run the nightly job through your scheduler (1 min)

```bash
uv run python gym/166-a-scheduler-from-scratch/task.py
```

It prints the DAG, one valid order, the cycle that "orders needs report" makes, and three made-up nights. What it printed on our server with the solution (shortened):

```
one valid order: ['pickup', 'rides', 'expect', 'orders', 'check', 'report']
with 'orders needs report': the tasks are in a cycle: orders -> check -> report -> orders

the day's file never came:
    pickup: ok
    rides: ok
    expect: FAILED (no file for the day: exit code 3)
  status: {'pickup': 'success', 'expect': 'failed', 'orders': 'upstream_failed', 'rides': 'success', 'check': 'upstream_failed', 'report': 'upstream_failed'}

a broken file of rides:
    pickup: ok
    rides: FAILED (wrong header in the rides file)
    expect: ok
    orders: ok
    check: ok
    report: ok
  status: {'pickup': 'success', 'expect': 'success', 'orders': 'success', 'rides': 'failed', 'check': 'success', 'report': 'success'}
```

Look at the second night: `rides` failed and the report still ran, because nothing below `rides` needs it.

### 3. The lab: graphlib, Airflow, and the real nights (3 min)

[`scheduler_lab.py`](../../labs/166-a-scheduler-from-scratch/scheduler_lab.py) uses the finished `src/scratch/systems/scheduler.py`, so it works before you fill your gaps. It imports **Airflow** (the scheduler most companies use; the lead already ran `uv add apache-airflow dbt-core dbt-postgres`, so it is installed) only to build DAGs in memory: nothing of Airflow is started. Importing it creates a `logs/` folder in Airflow's home folder, which the script sets to the project's `data/airflow` (ignored by git). Part 5 runs the real steps of `nightly.sh` in a practice folder, `/tmp/orbit-166`, which it deletes and makes again at every run; your `data/` is not touched. About three minutes, most of it the million-task graphs of part 3 (add `--skip-speed` to leave them out):

```bash
uv run python labs/166-a-scheduler-from-scratch/scheduler_lab.py
```

What it printed on our server (shortened; the full output is in [`results.md`](../../labs/166-a-scheduler-from-scratch/results.md)):

```
1. The nightly job as a DAG (pipelines/nightly.sh)
   ours,     topological_order: ['pickup', 'rides', 'expect', 'orders', 'check', 'report']
   graphlib, static_order:      ['pickup', 'rides', 'expect', 'orders', 'check', 'report']
   ours,     layers:            [['pickup', 'rides'], ['expect'], ['orders'], ['check'], ['report']]
   Airflow,  topological_sort:  ['pickup', 'expect', 'orders', 'rides', 'check', 'report'] valid by our rules: True
   valid orders among all 720: 6
2. A cycle: someone adds 'orders needs report'
   ours:     CycleError, ['orders', 'check', 'report', 'orders']
   graphlib: CycleError, ['orders', 'check', 'report', 'orders']
   Airflow:  the arrow report >> orders was accepted
             topological_sort() still returns: ['pickup', 'expect', 'orders', 'check', 'report', 'rides']
             check_cycle(): Cycle detected in Dag: nightly_cycle. Faulty task: report
3. Speed: one valid order of a random DAG (median of 5 runs, milliseconds)
   1,000,000   2,999,957        9779.6             9689.3                  10535.0   True
4. Workers: the six steps as pauses of known length (seconds)
   max_workers=1: median 1.703 s over 3 runs, ...
   max_workers=2: median 1.102 s over 3 runs, ...
5. Real nights: the steps of pipelines/nightly.sh run by our scheduler, in /tmp/orbit-166
   a broken file of rides (2018-08-05):
     pickup  success          0.06 s
     expect  success          0.06 s
     orders  success          0.44 s
     rides   failed           0.06 s  exit code 1
     check   success          0.07 s
     report  success          0.21 s
     report: 2018-08-05     276    312  42,272.07
   pipelines/nightly.sh on the same broken file (2018-08-06):
     exit code 1; stderr: nightly FAILED: day=2018-08-06 step=rides-2019-01 exit=1 log=...
     report: none (check and report never ran)
```

What to look at:

- **Parts 1 and 2:** three tools, the same DAG. Our order and `graphlib`'s are identical; Airflow's is another valid one. All three catch the cycle, Airflow only when it checks the whole DAG.
- **Part 3:** a million tasks in about ten seconds, the same as `graphlib`.
- **Part 4:** two workers cut 1.7 s to 1.1 s, the critical path, and no further.
- **Part 5:** the real commands. The night whose file never came holds back exactly `orders`, `check` and `report`; the broken rides hold back nothing, while `nightly.sh` loses the report.

We ran the script three times: every result was the same except the timings.

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_systems_scheduler.py
```

[`tests/test_scratch_systems_scheduler.py`](../../tests/test_scratch_systems_scheduler.py) compares our scheduler with **`graphlib`** (the exact order, the exact layers and the exact cycle, on 300 random DAGs and 100 graphs with a loop) and with **Airflow** (valid orders both ways, the same roots and leaves, a cycle found by `check_cycle()` exactly when we find one; skipped if Airflow is not installed). It also checks `run()` with one and four workers, the failures, a cycle or a missing action refused before anything runs, two workers really running two tasks at once, and a chain of 100,000 tasks. On ours: `572 passed` in about 3 seconds.

The module uses only Python's standard library. Use it like this:

```python
from scratch.systems.scheduler import NIGHTLY, find_cycle, layers, run, topological_order

order = topological_order(NIGHTLY)  # one valid order; CycleError if there is none
groups = layers(NIGHTLY)  # what can run at the same time
loop = find_cycle({**NIGHTLY, "orders": ["expect", "report"]})  # the cycle, or None
result = run(NIGHTLY, {task: (lambda: None) for task in NIGHTLY}, max_workers=2)
print(result.status, result.started, result.seconds)
```

### What you built

- A scheduler written by you: the heart of Kahn's algorithm, the three-color cycle check and the skipping of a failed task's descendants: [`gym/166-a-scheduler-from-scratch/task.py`](../../gym/166-a-scheduler-from-scratch/task.py)
- The finished module, the first piece of a new part of the library, `scratch.systems`: `NIGHTLY`, `build_graph()`, `topological_order()`, `layers()`, `find_cycle()`, `descendants()`, `is_valid_order()`, and `run()` with workers, statuses and timings: [`src/scratch/systems/scheduler.py`](../../src/scratch/systems/scheduler.py), with tests against `graphlib` and Airflow in [`tests/test_scratch_systems_scheduler.py`](../../tests/test_scratch_systems_scheduler.py)
- A lab that compares three schedulers on the nightly job, a cycle and a million tasks, measures what two workers save, and runs the real nightly steps on three nights against `nightly.sh`: [`labs/166-a-scheduler-from-scratch/scheduler_lab.py`](../../labs/166-a-scheduler-from-scratch/scheduler_lab.py), with every number in [`results.md`](../../labs/166-a-scheduler-from-scratch/results.md)
- An answer for Olu: "Each step now says what it needs, and the scheduler works out the order by itself: our night has 6 valid orders, and a thousand tasks take it 2 ms. On a night with a broken rides file, the rides step failed and the orders report was still written, where the script stopped and wrote none; on a night whose file never came, only the three steps that need it were held back. Maya's job can say 'after orders' instead of guessing an hour. What it cannot do yet: start by itself at night, remember past runs, retry: that is Airflow, next."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **task** is one step of work; "B needs A" is a **dependency**, drawn as an arrow A → B; a **DAG** is a set of tasks and arrows with no loop; a **topological order** lists every task after the tasks it needs; a **cycle** is a loop of arrows.

**1.** What do the three words of "directed acyclic graph" say about Orbit's nightly job?

- A. Directed: a person directs it; acyclic: it runs once a year; graph: it draws a chart
- B. Directed: it has one root; acyclic: it has no leaves; graph: it is stored in a database
- C. Directed: the tasks run in alphabetical order; acyclic: no task runs twice; graph: it has six tasks
- D. Graph: tasks joined by arrows; directed: each arrow points one way ("expect needs pickup" is not "pickup needs expect"); acyclic: following the arrows never leads back to where you started

**Your answer:**

**2.** Kahn's algorithm starts on the nightly job (pickup, expect needs pickup, orders needs expect, rides, check needs orders, report needs check). Which tasks are in the queue at the start, and why?

- A. All six, in the order they were written
- B. `pickup` and `rides`: they wait for nobody (in-degree 0)
- C. Only `report`, the last task
- D. Only `pickup`, because it comes first in the script

**Your answer:**

**3.** How many valid orders do the six steps of the nightly job have, out of the 720 ways to line them up?

- A. 1
- B. 2
- C. 6
- D. 720

**Your answer:**

**4.** On the job with "orders needs report" added, Kahn's algorithm placed `pickup`, `rides` and `expect`, then found its queue empty with 3 of 6 tasks placed. What does that show?

- A. There is a cycle: the tasks left over (`orders`, `check`, `report`) each wait for another one of them and can never start
- B. The algorithm has a bug: it should place all six
- C. Three tasks have no action
- D. The night is done: the other three tasks are optional

**Your answer:**

**5.** The cycle check colors tasks **new**, **on the path** and **done**. Why is a task that was already seen, but is **done**, not a cycle?

- A. Because done tasks have been run already
- B. Because "done" means it and everything below it were looked at without finding a loop; reaching it again only means two arrows lead into it (a diamond), which is allowed. Only a task **on the current path** closes a loop
- C. Because the third color is only there to make the walk faster
- D. Because a cycle needs at least ten tasks

**Your answer:**

**6.** On 5 August a month of rides had the wrong header. What did our scheduler do with the real steps, and what did `nightly.sh` do on 6 August with the same file?

- A. Both wrote the report, because the rides step is optional in both
- B. Both stopped at the rides step and wrote no report
- C. Our scheduler stopped every task; `nightly.sh` wrote the report
- D. Our scheduler marked `rides` failed and still ran `check` and `report` (nothing downstream of `rides` needs it), so the report was written; `nightly.sh` stopped at the rides step with exit code 1, and `check` and `report` never ran

**Your answer:**

**7.** With pauses of 1.7 s in total, one worker took 1.703 s and two workers 1.102 s. Why not 0.85 s, half of 1.7?

- A. Two threads of Python can never run at the same time
- B. The second worker started late
- C. The timer is not precise below one second
- D. The night cannot be shorter than its longest chain of tasks, pickup → expect → orders → check → report, 1.1 s of steps that must wait for each other; only `rides` (0.6 s) could run beside it

**Your answer:**

**8.** What did Airflow 3.4.1 do with the arrow `report >> orders`, which closes a loop?

- A. It refused the arrow at once with an error
- B. It deleted the task `orders`
- C. It accepted the arrow, and its `topological_sort()` still returned an order; `dag.check_cycle()`, which Airflow runs on every DAG file it reads, raised "Cycle detected in Dag ... Faulty task: report"
- D. It ran the tasks in a loop until one failed

**Your answer:**

**9.** Our order of the nightly job was `pickup, rides, expect, orders, check, report`, the same as `graphlib`'s; Airflow's was `pickup, expect, orders, rides, check, report`. Which is right?

- A. Only ours, because `graphlib` agrees with it
- B. Only Airflow's, because it matches the order of `nightly.sh`
- C. All of them: each lists every task after the tasks it needs, and a DAG has several valid orders (6 here); ours equals `graphlib`'s because both use Kahn's algorithm with the same first-come first-served tie rule
- D. None: a real order must put `rides` last

**Your answer:**

**10.** Our `find_cycle()` keeps its own list `path` instead of calling itself for each child. Why?

- A. Python allows about 1,000 calls waiting at once; a chain of tasks can be much longer (the tests use 100,000), and a list used as a stack has no limit but memory
- B. A recursive walk cannot find cycles
- C. Lists are faster than functions in every case
- D. Airflow requires it

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Task, dependency:** a step of work; "B needs A" means B may start only after A has finished well.
- **DAG:** directed acyclic graph, tasks joined by one-way arrows with no loop.
- **Topological order:** every task after every task it needs.
- **Cycle:** a loop of arrows; no task in it can ever start.

### Data engineering

**1. Write a function that runs tasks in dependency order.**

*Kahn's algorithm with the work in the middle: counts, a queue, release the children on success, skip the descendants on failure, refuse a cycle.*

**2. Implement a topological sort.**

*Two ways: counting (Kahn) and depth-first (a task written after everything it needs); their cost; what happens on a cycle.*

**3. Why can't cron handle dependencies between jobs, and what does an orchestrator add?**

*Time-based against "after"; the late night; the one-script workaround and its price; clock, history, retries, backfill.*

**4. How do you run independent tasks in parallel, and what limits the speed-up?**

*Layers, a pool of workers, the critical path, the width of the DAG.*

### Algorithms

**5. *Course Schedule*: given courses and prerequisites, can every course be finished?**

*Courses are tasks, prerequisites are arrows, the answer is "no cycle"; Kahn counts the courses placed.*

**6. How do you detect a cycle in a directed graph? Why three colors?**

*New, on the path, done; the diamond; an explicit stack; and the undirected case, which is different.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers three:

| Question | In our words | Where the answer is |
|---|---|---|
| DE 170 | Implement a topological sort | Theory parts 3 and 4 (a valid order, Kahn's algorithm traced on the nightly job, its cost measured), practice step 1 (gap 1), and the model answer of interview question 2 (Kahn and depth-first) |
| DE 179 | Write a simple DAG executor: run tasks in dependency order | Theory part 7 (the run loop, statuses, skipping descendants, the real nights), practice steps 1 and 3, and the model answer of interview question 1 (the code) |
| ML 18 | *Course Schedule* (LeetCode 207): can all courses be finished, given their prerequisites? (topological sort) | Theory part 5 (cycles, the two ways to find one, *Course Schedule* and *Course Schedule II*), practice step 1 (gap 2 and its *Course Schedule* test), and the model answer of interview question 5 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 166 | [A scheduler from scratch](phase-15-orchestration-dbt/166-a-scheduler-from-scratch.md) | Scratch | 7/10 | 9/10 | 2027-08-14 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 166 · A scheduler from scratch | Scheduler by hand (scratch.systems.scheduler): Kahn's algorithm, three-color cycle check, run() with workers; nightly job as a DAG of 6 tasks; checked against graphlib and Airflow 3.4.1 | nightly: 6 valid orders of 720; same order, layers and cycles as graphlib on 400 random graphs; Airflow: valid orders both ways, same cycle verdict; real nights: broken rides file -> report still written (nightly.sh: none) | order of 1,000,000 tasks / 2,999,957 arrows: ours 9.8 s, graphlib 10.5 s (median of 5); 2 workers 1.102 s vs 1 worker 1.703 s (critical path 1.1 s) | `uv run python labs/166-a-scheduler-from-scratch/scheduler_lab.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution. (The lab's practice folder `/tmp/orbit-166` is outside the project; delete it with `rm -rf /tmp/orbit-166` when you are done.)

```bash
git status
git add -A
git commit -m "Iteration 166: a scheduler from scratch"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Run it every night: cron', theory part 4, "The trap of `set -e`": "Inside a function called in an `if` (or with `&&`, `||`), bash switches `-e` off", so "the one step written as a shell function, the report, ends every command with `|| return`". A step that fails without saying so is the worst case for any scheduler, ours included: this page's scheduler decides everything from whether a step succeeded.
*Why not the others:* A: `|| return` changes nothing when the command works. B: `return` only leaves the function; the report is written by DuckDB and a rename. D: cron runs the script, and bash runs its functions.

**2. C.** Taught in 'Run it every night: cron', theory part 4: the marker "answers one question cheaply: 'is this day completely done?'. Our script checks it to skip work; a later job ... checks it before reading, instead of reading a half-finished day." On this page a scheduler knows that a task finished without such a file, because it started the task and saw its result.
*Why not the others:* A: the file is empty. B: the run lock is `flock` on another file. D: cron mails what a job prints; the marker prints nothing.

**3. D.** Taught in 'Run it every night: cron', theory part 4: `expect` "checks that the logical date's file is in the drop folder" and fails when "the file has not come: exit 3". On this page, the night of 4 August shows that exit code 3 in our scheduler, and the three steps that need the file held back.
*Why not the others:* A: broken rows are counted by the orders step, which does not fail for them. B: a held lock gives exit code 75, before any step. C: a done day stops the script with exit code 0.

**4. B.** Taught in 'Run it every night: cron', theory part 9: "No dependencies between jobs ... the `_SUCCESS` marker that a later job can check ... a graph of tasks and arrows, run in the right order". This page builds that graph.
*Why not the others:* A: a later crontab line is the guess the page warned about. C: the lock stops two runs of the same job; it says nothing about the order of two jobs. D: the page named the fix.

**5. D.** Taught in 'Idempotency: safe to run twice', theory part 1: "A pipeline is run again far more often than people plan for: it crashes ...; a scheduler retries ...; somebody reloads old days (a backfill) ...; the input arrives twice." On this page, a scheduler that reruns failed tasks is only safe with idempotent tasks.
*Why not the others:* A: cron starts any command. B: idempotency is about the result, not the speed. C: an idempotent job can fail; it is safe to run again after.

**6. A.** Taught in 'Drill: trees level by level', theory part 2: "At the moment a new level starts, the queue holds exactly the nodes of that level and nothing else. So read its length once, and pop exactly that many." The layers of this page are found the same way: the tasks ready at the start of a round.
*Why not the others:* B: one queue is enough. C: sorting would destroy the order of the walk. D: possible, but slower and not what that page did.

**7. B.** Taught in 'Drill: trees level by level', theory part 6: "On a chain of 100,000 nodes it raised `RecursionError`, while the loop with a queue answered in 17.6 ms". The default limit is 1,000 waiting calls. This page's cycle check is written as a loop for the same reason.
*Why not the others:* A: it did not answer at all. C: Python stops the recursion with an error before memory runs out. D: it raises an error, it does not return the limit.

**8. A.** Taught in 'Drill: trees level by level', theory part 8: breadth-first held "524,288 nodes waiting at once, 4.33 MB", depth-first "20 nodes waiting, about 800 bytes": a queue holds the widest level, a stack the height. On this page, Kahn's queue holds the tasks that are ready at once, and the cycle check's stack the current chain.
*Why not the others:* B: neither walk keeps the whole tree waiting. C: the two numbers are the other way round. D: the queue holds the widest level, half a million on a full tree.

**9. A.** Taught in 'Drill: ancestors and trees as text', theory part 10: "pop a node, write it, then push its right child **before** its left child, so that the left one comes off first." A stack is last in, first out. This page's cycle check uses a list as a stack the same way.
*Why not the others:* B: the values of the children have nothing to do with it. C: both orders push the same two children. D: the other order writes the right subtree first, which is not preorder.

**10. B.** Taught in 'Test the pipeline', theory part 4: "`@pytest.mark.parametrize` writes the test once and gives it a list of inputs; pytest runs it once per input, and reports each run as a test of its own ... One failing input does not hide the others." This page's tests run one test on 300 random graphs that way, which is why the count is 572.
*Why not the others:* A: parametrize does not run anything in parallel. C: every input runs, every time. D: skipping is `pytest.mark.skip` or `importorskip`.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 2: a graph is boxes (nodes) and arrows (edges); directed means each arrow has one direction; acyclic means no loop. The nightly job has six tasks and four arrows.
*Why not the others:* A: the words are about the shape of the arrows, not people or calendars. B: the nightly job has two roots (`pickup`, `rides`) and two leaves (`report`, `rides`). C: the order is set by the arrows, not by the alphabet; "acyclic" is about loops of arrows, not about running twice.

**2. B.** Theory part 4: the queue starts with every task whose count of parents to wait for is 0: `pickup` and `rides`, in the order they were written.
*Why not the others:* A: `expect`, `orders`, `check` and `report` each wait for one parent. C: `report` waits for `check`; it is the last to be ready. D: `rides` needs nothing either; the script's line is not the DAG.

**3. C.** Theory part 3: the lab checked all 720 orderings and found 6: the five orders steps keep their line, and `rides` can stand in any of the 6 places around them.
*Why not the others:* A: only a DAG that is one chain has a single order; `rides` is free. B: not a count the lab found. D: most orderings put some task before what it needs (for example `report` first).

**4. A.** Theory part 5, way 1: fewer tasks placed than tasks means some tasks wait forever. `orders` waits for `report`, which waits for `check`, which waits for `orders`.
*Why not the others:* B: the algorithm did the right thing: no valid order exists. C: actions play no part in finding an order. D: no task is optional; the three were left over because of the loop.

**5. B.** Theory part 5: in the diamond (`d` needs `b` and `c`, both need `a`), the walk reaches `d` a second time from `c`. `d` is done, not on the path, so it is skipped. With two colors it would look like a loop.
*Why not the others:* A: the walk only looks at arrows; nothing is run. C: the third color is what makes the answer right. D: one task needing itself is already a cycle (`['a', 'a']`).

**6. D.** Theory part 7, the table of real nights: `rides` failed with exit code 1, and `check` and `report` ran, because they need `orders`, not `rides`; the report of 5 August was written. `nightly.sh` stopped at `rides-2019-01` with exit code 1, and 6 August got no report.
*Why not the others:* A: `nightly.sh` stops at the first failed step. B: our scheduler holds back only the failed task's descendants, and `rides` has none. C: the other way round.

**7. D.** Theory part 6: with enough workers a night takes the time of its critical path, the longest chain of tasks that must wait for each other: 0.2 + 0.1 + 0.5 + 0.1 + 0.2 = 1.1 s. Only `rides` could run beside the chain, so halving is impossible.
*Why not the others:* A: these tasks were pauses, during which Python lets another thread run; the measured 1.102 s shows they overlapped. B: both roots started at once. C: 1.703 and 1.102 s were steady over three runs, and match 1.7 and 1.1 s.

**8. C.** Theory part 8: Airflow accepted the arrow, `topological_sort()` returned `pickup, expect, orders, check, report, rides`, and `check_cycle()` raised "Cycle detected in Dag: nightly_cycle. Faulty task: report". Airflow runs that check on every DAG file it reads and refuses a file with a loop.
*Why not the others:* A: the arrow itself raised nothing. B: Airflow does not change a DAG. D: a DAG with a loop is never run; that is the point of the check.

**9. C.** Theory parts 3 and 8: all three lists put every task after the tasks it needs, so all are valid; the nightly job has 6 valid orders. Ours and `graphlib`'s are the same because both use Kahn's algorithm and break ties first-come first-served; Airflow sorts in passes with its own tie rule.
*Why not the others:* A and B: agreeing with one tool or with the script does not make another valid order wrong. D: `rides` may go anywhere.

**10. A.** Theory part 5: a recursive walk waits on one call per task of the chain, and Python stops at about 1,000; our tests run the walk on a chain of 100,000 tasks and on a loop of 100,000. Airflow's own check is written as a loop for the same reason.
*Why not the others:* B: the recursive version finds cycles too (interview answer 2), on graphs that are not too deep. C: speed is not the reason; the limit is. D: Airflow does not see our code.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Write a function that runs tasks in dependency order.

The version an interviewer expects, standard library only. We checked it against `scratch.systems.scheduler.run()` on 300 random DAGs with failures: the same statuses every time.

```python
from collections import deque


def run_in_order(deps, actions):
    """deps: {task: [tasks it needs]}; actions: {task: function}. Returns {task: status}."""
    children = {t: [] for t in deps}
    waiting = {t: 0 for t in deps}
    for task, needs in deps.items():
        for need in set(needs):
            children.setdefault(need, [])
            waiting.setdefault(need, 0)
            children[need].append(task)
            waiting[task] += 1
    ready = deque(t for t, n in waiting.items() if n == 0)
    status = {}
    while ready:
        task = ready.popleft()
        try:
            actions[task]()
        except Exception:
            status[task] = "failed"
            stack = list(children[task])  # skip everything downstream
            while stack:
                below = stack.pop()
                if below not in status:
                    status[below] = "upstream_failed"
                    stack.extend(children[below])
            continue
        status[task] = "success"
        for child in children[task]:
            waiting[child] -= 1
            if waiting[child] == 0:
                ready.append(child)
    if len(status) < len(waiting):
        raise ValueError("cycle among: " + ", ".join(map(str, set(waiting) - set(status))))
    return status
```

- **Talk through it:** build the **adjacency list** (children) and the **in-degree** (waiting) of each task; a queue of tasks with in-degree 0; pop, run, and on success decrement each child, enqueueing at 0. O(V + E) besides the tasks' own work.
- **Failures:** on an exception, mark the failed task and all its **descendants** (a walk over children) as **upstream_failed**; independent branches continue (Airflow's default trigger rule, `all_success`).
- **Cycles:** tasks never reached mean a cycle. This short version finds it at the end; a real one checks first (three-color DFS), before running anything.
- **Follow-ups:** parallelism (a pool of workers; submit while ready and a worker is free, release children when a future completes: our `run(max_workers=...)`); retries with backoff; **idempotent** tasks so retries are safe; timeouts; persisting state so a crashed run resumes.

#### 2. Implement a topological sort.

- **Kahn (BFS, counting):** in-degrees, a queue of in-degree-0 nodes, pop, append, decrement children; if fewer than V nodes come out, there is a **cycle**. O(V + E) time, O(V) extra memory. Code: theory part 4.
- **DFS (postorder):** a node is appended after everything it needs; with "needs" lists, the postorder is already a valid order (with child lists, reverse it). Three colors to catch cycles:

```python
def topo_dfs(deps):
    """Topological order by depth-first search: a task is written after everything it needs."""
    NEW, ON_PATH, DONE = 0, 1, 2
    color, order = {}, []

    def visit(task):
        color[task] = ON_PATH
        for need in deps.get(task, []):
            if color.get(need, NEW) == ON_PATH:
                raise ValueError(f"cycle through {need}")
            if color.get(need, NEW) == NEW:
                visit(need)
        color[task] = DONE
        order.append(task)  # all its needs are already in `order`

    for task in deps:
        if color.get(task, NEW) == NEW:
            visit(task)
    return order
```

- **Which to choose:** Kahn gives **layers** for free (what can run in parallel) and has no recursion; recursive DFS hits Python's ~1,000 limit on long chains (use an explicit stack, as our `find_cycle()` does). Both O(V + E).
- **Not unique:** a DAG usually has many orders (the nightly job: 6 of 720). For a deterministic answer, break ties by insertion order (`graphlib` does) or by name (a heap: O((V + E) log V)).
- **Standard library:** `graphlib.TopologicalSorter(graph).static_order()`, `CycleError` with the cycle.

#### 3. Why can't cron handle dependencies between jobs, and what does an orchestrator add?

- **cron is time-based:** a line says "at 03:00", never "after job X succeeded". Spacing lines by guesses breaks on a late file or a slow step (orders at 03:00 runs on nothing; the report at 03:30 reports an empty day) and wastes time on good nights.
- **The one-script workaround** (our `nightly.sh`) fixes the order but hard-codes one sequence, runs nothing in parallel, and fails **all-or-nothing**: a broken rides file stopped the orders report (measured: exit 1 at the rides step, no report). Cross-team dependencies fall back to polling marker files at a guessed hour.
- **An orchestrator** (Airflow, Dagster, Prefect) models the pipeline as a **DAG** and triggers each task when its upstream succeeded, plus: a schedule with time zones; a **metadata database** with the history of every run; **retries** with backoff and **alerts**; **backfill** and catchup by logical date; **sensors** and data-aware triggers between pipelines; concurrency limits (pools); a UI and logs per task.

#### 4. How do you run independent tasks in parallel, and what limits the speed-up?

- **Layers / ready set:** a task can run when all its parents are done; Kahn's loop with a **worker pool**: submit ready tasks while workers are free, and on each completion release the children (`graphlib`'s `get_ready()` / `done()` API is built for this).
- **The limit:** the **critical path**, the longest chain by duration. Ours: 1.7 s of work, 1.1 s critical path; one worker 1.703 s, two workers 1.102 s; a third worker adds nothing because the DAG is never three wide.
- **In practice:** also bounded by shared resources (database connections, an API's rate limit: **pools** and concurrency limits), and tasks must be safe to run side by side (no two tasks writing the same partition).
- **Threads or processes:** threads for tasks that wait (I/O, subprocesses, network); processes or separate workers for heavy Python computation, because of the GIL (the global interpreter lock: one thread at a time runs Python code).

#### 5. *Course Schedule*: given courses and prerequisites, can every course be finished?

```python
from collections import deque


def can_finish(num_courses, prerequisites):
    """LeetCode 207: [a, b] means b must be taken before a."""
    children = [[] for _ in range(num_courses)]
    waiting = [0] * num_courses
    for course, before in prerequisites:
        children[before].append(course)
        waiting[course] += 1
    ready = deque(c for c in range(num_courses) if waiting[c] == 0)
    taken = 0
    while ready:
        course = ready.popleft()
        taken += 1
        for nxt in children[course]:
            waiting[nxt] -= 1
            if waiting[nxt] == 0:
                ready.append(nxt)
    return taken == num_courses
```

- **The model:** courses are nodes, `[a, b]` is the edge b → a; "all can be finished" ⇔ the graph is a **DAG** ⇔ Kahn places all `num_courses`. O(V + E). Checked on 300 random cases against our `find_cycle()`.
- **Course Schedule II** (210): return the order instead of the count (collect the popped courses; return `[]` if fewer than `num_courses`).
- **Alternative:** three-color DFS, `False` on reaching a gray node; mention recursion depth for long chains.
- **Edge cases:** no prerequisites (true), a self-prerequisite `[0, 0]` (a cycle of one: false), repeated pairs (count each, or deduplicate consistently).

#### 6. How do you detect a cycle in a directed graph? Why three colors?

- **Three-color DFS:** white (unvisited), gray (on the current recursion path), black (finished). An edge to a **gray** node is a **back edge**: a cycle; the gray path from that node to the current one, plus the edge back, is the cycle itself. O(V + E).
- **Why not two:** an edge to a **black** node is a forward or cross edge (a diamond: two paths to one node), not a cycle. "Visited / not visited" cannot tell them apart.
- **Alternatives:** Kahn's algorithm (nodes left over ⇒ a cycle exists, but it does not name it); iterative DFS with an explicit stack for deep graphs (Airflow's `detect_cycle` and `graphlib` do this).
- **Undirected graphs are different:** there, any edge to a visited node other than your parent is a cycle (or use union-find); the gray/black distinction is for directed graphs.

### Answers: practice

The three gaps of `gym/166-a-scheduler-from-scratch/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `topological_order()`, inside `for child in children[task]:`, replace `pass` with:

```python
waiting[child] -= 1
if waiting[child] == 0:
    ready.append(child)
```

On the nightly job, placing `pickup` takes `expect` from 1 to 0, so `expect` joins the queue behind `rides`: the order becomes pickup, rides, expect, orders, check, report.

**Gap 2**, in `find_cycle()`, replace the line `return []  # replace this line` with:

```python
return path[path.index(child) :] + [child]
```

and, under `elif color[child] == NEW:`, replace `pass` with:

```python
color[child] = ON_PATH
path.append(child)
todo.append(iter(children[child]))
```

On the broken job, the path grows `pickup, expect, orders, check, report`; the child of `report` is `orders`, on the path, so the cycle is `path[2:] + ["orders"]` = `['orders', 'check', 'report', 'orders']`.

**Gap 3**, in `run()`, in the `except` branch before `continue`:

```python
for below in descendants(children, task):
    status[below] = UPSTREAM_FAILED
```

When `expect` fails, its descendants `orders`, `check` and `report` are marked; `rides` is not among them and runs.

---

<!-- nav:start -->
**Previous:** [165 · Review: agents](../phase-14-agents/165-review-agents.md) · **Next:** [167 · Airflow: the first DAG](167-airflow-the-first-dag.md) · [Phase 15: Pipelines on a schedule](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 45 iterations)
<!-- nav:end -->
