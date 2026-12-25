# 027 · Review: the whole loop, small

`ML` · `Review` · [Phase 02: One model, end to end](README.md) · 30 minutes

**Goal:** check what stayed from the whole phase, with two quizzes that cover all seven pages; then prepare three answers that almost every machine learning interview asks for: your first model explained to someone who has never programmed, the first draft of the story of your project, and an honest account of how you use AI assistants in your work.

**You will learn:** how the seven pages of this phase fit into one loop and one checklist that you run before you call any model good; how to explain a model and its result to a **stakeholder** (a person who is affected by a system, or decides about it, without building it); what a **project deep dive** is and the layers an interviewer digs through; how to tell your project with the **STAR method** (situation, task, action, result) and real numbers, weak results included; and what **AI-assisted work** is, and how to describe yours: what you hand over, how you check it, a failure you caught, and where you do not use an assistant.

**Words you need first:**

- **Model, label, prediction:** from 'The first prediction'. A **model** is a rule that takes an example (here, one order) and gives a **prediction**; the **label** is the right answer, `late` = 1 if the order arrived on a later day than the shop promised, 0 if not.
- **Baseline, accuracy:** also from 'The first prediction'. The **baseline** is the simplest sensible prediction, "every order arrives on time"; **accuracy** is right predictions divided by all predictions.
- **Training set, test set:** from 'Look before you model'. The model learns from the **training set** (77,867 orders bought before 1 June 2018) and is scored once on the **test set**, the exam (18,603 orders bought from that day on, 672 of them late).
- **Probability:** a number from 0 to 1 that says how likely something is; 0.08 means 8 times in 100 ('The first model, end to end').
- **STAR:** Situation, Task, Action, Result, the four parts of a story about your work ('Review: talking to a model').
- **Interview folder:** `interview/` holds everything you prepare for the interview itself; [its README](../../interview/README.md) says what goes where.

> **From Kenji, head of the machine learning platform:** Next month Leo's team starts calling customers from your list, and we start interviewing for a second machine learning engineer. Three things before that. Explain the model to Leo's agents in one minute: none of them has ever written code, and they must know how far to trust the list. Write down the story of how the model was built, with the real numbers, the weak ones too: the hiring panel will ask every candidate for exactly such a story, and you are on the panel. And we now ask every candidate how they use AI assistants, so write your own honest answer first.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about the whole phase, then check them | 5 min |
| [Theory](#theory) | Read the phase as one loop and one checklist, and how to explain a model, tell a project and talk about AI assistants | 5 min |
| [Practice](#practice) | Write the explanation, the first draft of your project story, and your answer about AI assistants | 10 min |
| [Quiz after](#quiz-after) | Answer 10 harder questions about the whole phase, then check them | 5 min |
| [Interview questions](#interview-questions) | Tell your project story out loud, then compare | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

This is the review that ends the phase, so both quizzes cover all of it. These ten questions come back to every page of the phase, one or two per page, and none of them repeats a question those pages asked. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 027` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: an **order is late** when it arrived on a later day than the shop promised. The **baseline** "every order arrives on time" is the simplest prediction. **Accuracy** is right predictions divided by all predictions. The **test set** (the exam) is the orders a model never sees while it learns. **pandas** is the Python library for tables of data, and its table is the **DataFrame**. A **probability** is a number from 0 to 1 that says how likely something is.

**1.** *(review: 'The first prediction')* The guess "always late" catches all 6,534 late orders. Why would Leo still not use it?

- A. Its accuracy, 6.77%, is below 50%, and scikit-learn refuses to keep a model that scores under 50%
- B. It would warn all 96,470 customers, 89,936 of them about an order that arrives on time: the late orders caught only mean something next to how many warnings are wasted
- C. It catches only half of the late orders
- D. It needs the delivery date as an input, which is not known at the purchase

**Your answer:**

**2.** *(review: 'The first prediction')* `uv add pandas scikit-learn` named two libraries, but the lock file `uv.lock` (the file with the exact version of every installed package) grew from 78 to 86 packages. Why eight?

- A. uv installs every library twice, once for the tests
- B. uv also upgraded all the packages that were already in the lock file
- C. The two libraries need other libraries to run (their dependencies), such as scipy, joblib and python-dateutil, and the lock file pins the exact version of every package installed, those included
- D. pandas and scikit-learn are each split into four packages

**Your answer:**

**3.** *(review: 'Look before you model')* `orders.isna().sum()` printed 14 next to the column `order_approved_at`. How does that one line count?

- A. `isna()` gives True for every empty cell and False for every filled one, and `sum()` adds up the Trues of each column, because True counts as 1
- B. It counts the rows where the column holds the number 0
- C. It counts the orders that were never approved, so 14 orders were canceled
- D. It adds up the values of each column, skipping the empty ones

**Your answer:**

**4.** *(review: 'Look before you model')* The exam holds 18,603 orders, 672 of them late (3.61%). Why not make it much smaller, say 2,000 orders?

- A. scikit-learn needs at least 10,000 rows in a test set
- B. A smaller exam would have a different late share by definition
- C. The training set would then be too big to fit into memory
- D. At 3.61% late, 2,000 exam orders would hold only about 72 late ones: too few to measure well how many of them a model catches. A rare class needs an exam big enough to hold enough of it

**Your answer:**

**5.** *(review: 'The first model, end to end')* The pipeline's `StandardScaler` (the step that turns each value into (value − average) ÷ spread) learned from the training orders an average distance of 608.58 km and a spread of 591.79 km. What does it turn a distance of 1,200 km into?

- A. About −1.0
- B. About 0.5
- C. About 1.0
- D. About 2.0

**Your answer:**

**6.** *(review: 'The first model, end to end')* The exam order the model was surest about, with a probability of 0.991, has a seller 8,678 km from the customer. What is the lesson?

- A. A model can be very sure for a wrong reason: 8,678 km is more than the width of Brazil, so the map point is wrong, and the model believed it. Wild values must be found and treated, not trusted
- B. The order was surely late, so the model works well
- C. A probability above 0.99 is always right
- D. The distance of that order was missing and was filled with the median

**Your answer:**

**7.** *(review: 'From a business goal to an ML task')* Noor asked how much her 14.73% (the share of reviewed orders with 1 or 2 stars) could fall if the warnings work. The page multiplied the reviewed late orders by the share of them the model catches and by the drop in their angry share, and got about 14.33%. What made that answer honest?

- A. Only the first number (6,381 reviewed late orders) was measured; the share caught (one half) and the drop (from 62.47% to 50%) were assumptions, said out loud, for an A/B test to replace later
- B. All three numbers were measured on the shop's database
- C. It promised Noor exactly 14.33% for next year
- D. It used the model's accuracy as the share caught

**Your answer:**

**8.** *(review: 'How fast is your code?')* Why does the timer of that page read `time.perf_counter()` and not `time.time()`?

- A. `time.time()` is slower to call
- B. `perf_counter()` counts only the work of our program, so other programs can never make a timing slower
- C. They are the same clock under two names
- D. `perf_counter()` is Python's most precise stopwatch and only moves forward; `time.time()` is the clock on the wall, which can jump when the computer corrects its time

**Your answer:**

**9.** *(review: 'Drill: two numbers that add up')* Sam's payments are amounts in reais with cents, such as 0.10 and 0.20. Why does the table of edge cases say to store money as whole cents?

- A. Whole numbers take less memory, and memory is the limit
- B. In Python `0.1 + 0.2 == 0.3` is False (the sum is 0.30000000000000004), so a check for an exact total can miss a real pair; whole cents add up exactly
- C. A dictionary cannot hold numbers with a decimal point as keys
- D. Python rounds every number with a decimal point to a whole number anyway

**Your answer:**

**10.** *(review: 'How to read a paper')* A paper passed **peer review** (other researchers of the field read and judged it before it was published) at a big conference. What does that guarantee?

- A. That its experiments were repeated by the reviewers, so its numbers are certain
- B. That its method works on any data, ours included
- C. Nothing at all: peer review is a formality
- D. That experts read it and found it worth publishing; they rarely repeat the experiments, so its claims still need the reader's questions: compared with what, on which data, how big against the noise

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

The first two parts put the whole phase into one loop and one checklist, with the numbers we measured. The last four are new: how to explain a model to someone who does not build it, what a project deep dive is, how to tell your project as a story, and how to talk about AI assistants. Every word is explained the first time it appears.

### 1. The phase in one table

Seven pages, one model. What each one taught, and the number that proves it:

| Iteration | The idea in one line | A number we measured |
|---|---|---|
| 'The first prediction' | A label is a decision written in code; a baseline sets the bar; accuracy misleads when the answer you care about is rare | 6,534 of 96,470 delivered orders late (6.77%); "always on time" right 93.23% of the time, 0 late orders caught |
| 'Look before you model' | Look at the data before modeling; keep an exam the model never sees, split by time for things that happen in time | exam from 1 June 2018: 18,603 orders, 3.61% late, baseline 96.39%; a random split let a cheating rule catch 231 late orders, the split by time 0 |
| 'The first model, end to end' | The life of a model: data, features, split, train, evaluate, save, load and predict; a probability can rank even when its yes/no answer is useless | 76 late orders among the riskiest 5% (930) of the exam, against 33.6 at random; trained in 82 ms; a model file of 2,042 bytes |
| 'From a business goal to an ML task' | A goal becomes a task through an action, a prediction, a label and a ladder of numbers; seven steps for a design answer | 62.47% of late orders angry against 9.31% on time; the business metric 14.73%; late orders only 27.4% of the angry ones |
| 'How fast is your code?' | Time code properly, then read the growth from two or more sizes as an exponent | 100,000 orders: a set 10.1 ms, two loops 322 s; exponents (slopes on a log-log chart) about 1.16 and 2.11; predicted for a million: 154 ms and about 12 hours |
| 'Drill: two numbers that add up' | A coding round in six steps: restate, clarify, edge cases, plan, code, test; tests that catch broken code | a million numbers: dictionary 356 ms and 82.5 MB, two pointers on a sorted list 87 ms and 96 bytes |
| 'How to read a paper' | Three passes; every claim next to its evidence; an ablation shows which part did the work | our own ablation: 18 of 20 with reasoning and examples, 14 without the reasoning, 16 without the examples |

Read the exponent k as 'How fast is your code?' taught: ten times the input multiplies the time by 10^k (10 to the power k). For the set search, k = 1.16 means about 14 times instead of exactly 10, because caches (the processor's small fast memory) and fixed costs push the measured exponent a little above 1; it still reads as linear.

Put together, the first four pages are **one loop**, the same for every model of the course:

```
goal -> action -> label -> baseline -> look and split -> features -> train -> score next to the baseline -> save -> load and predict -> watch
```

Read it as: "a goal needs an action; the action needs a prediction with a label; the label gets a baseline; the data is looked at and the exam set aside; the model learns from features known at the moment of prediction; it is scored next to the baseline on the same exam; then it is saved, loaded by another program, and watched". Each later machine learning phase makes one arrow better; the last arrow, *watch*, is still empty, and later phases fill it.

### 2. One checklist before you call a model good

Every trap of this phase hides a number that looks good and means little. Run this list over any model, yours or a colleague's, before you say "it works":

1. **The label.** Is it written down in one function, and counted a second, independent way? By the minute, 7,826 orders would be late; by the day, 6,534. Both counts of the day label (Python and SQL) gave 6,534.
2. **Which examples.** Only examples whose answer is known: the 1,107 shipped orders have no answer yet, so they are not examples.
3. **The baseline on the same exam.** "Always on time" scores 93.23% on all orders but 96.39% on the exam. A model is compared with 96.39%, never with 93.23%.
4. **The split.** By time, for anything that happens in time. A random split put half of the training orders in a test order's future, and let a rule that cannot work in real life catch 231 late orders instead of 0. The split by time also showed that the exam is calmer than the past: 3.61% late against 7.53% in training.
5. **Features known at the moment of prediction.** Never the delivery date or the carrier date: they are filled in after the purchase.
6. **Everything learned from the training set only.** Medians for the gaps, averages and spreads for the scaling: inside the pipeline, `fit` sees the 77,867 training orders and nothing else.
7. **The score the user needs.** Leo calls one customer in twenty, so the score that matters is the late orders among the riskiest 5%, not the accuracy at the threshold 0.5 (the probability above which "late" is said), which equals the baseline.
8. **Honest limits.** What it misses (596 of the 672 late exam orders), and where its probabilities are off (8.96% on average on the exam, while 3.61% were late).
9. **How sure.** One exam of three calm months, with 672 late orders; compared with chance on the same orders; nothing tuned on the exam. Keeping the best of several models by their exam score would make that score look better than it is (the trap of trying many things, 'How to read a paper').
10. **Serving that fits the use.** A list each morning is a **batch** job (all open orders scored together on a schedule): about 222 orders a day, which take under half a second even at 1.84 ms each, and much less together, because a batch pays the fixed cost of a call (checking the input table, its column names and types, building arrays: the same work for one order or for thousands) only once.

### 3. Explaining a model to someone who does not build it

A **stakeholder** is a person who is affected by a system or decides about it without building it: Leo, whose agents will call customers from the list; Noor, who wants the angry share down; Sam, who pays for it. Interviews ask for this as "explain your model to a non-technical stakeholder". The question tests whether you understand your model well enough to say it simply, and whether people outside engineering can work with you.

'Review: talking to a model' gave the rules for explaining a language model: start with what it does for them, one everyday picture kept to the end, no jargon (the special words of a trade), one real number, say what it cannot do, about one minute, then ask. A model that gives a **result** adds two things:

- **Say what to do with it.** A stakeholder does not want to know how it works as much as what to do differently on Monday. "Call the top of the list first, and keep answering 'where is my order?' as today."
- **Turn the score into their units.** Leo's agents count calls, not percentages of a ranking. 76 late orders among 930 calls is 76 ÷ 930 = 0.082, so **about 8 calls in 100** reach a customer whose parcel will really be late. A random pick of 930 orders holds 33.6 late ones on average, 33.6 ÷ 930 = 0.036, so **about 4 in 100**. "Twice as many useful calls as picking at random" is a sentence an agent can repeat.

**One picture.** A good one for a ranking model: the nurse at the entrance of a hospital emergency room. She does not know for sure who is seriously ill. She looks at a few signs and sends the likeliest serious cases in first. Some of those turn out fine, and some serious cases wait longer than they should. That is the list exactly: it looks at a few signs (how far the parcel travels, how heavy it is, how many days were promised), puts the likeliest late orders first, calls some customers whose parcel arrives on time, and misses most late orders.

**Jargon swapped for everyday words:**

| Jargon | Everyday words |
|---|---|
| model | a rule learned from old orders |
| training | it looked at 77,867 old orders whose ending we know |
| feature | a sign it looks at: distance, weight, the days promised |
| probability 0.32 | "about 32 of 100 orders like this one were late" |
| threshold, ranking | who goes first on the list |
| test set | orders it had never seen, used to check it |

**A bad and a good opening,** for Leo's agents:

- Bad: "It is a logistic regression on three standardized features; its top 5% by predicted probability has 2.3 times the recall of random." True, and lost on the listener at the third word.
- Good: "Each morning you get a list of orders, the likeliest to be late at the top, like a nurse who sends the likeliest serious cases in first."

**Different stakeholders, different numbers.** The same model, three listeners: Leo's agents care about calls (8 useful calls in 100 against 4); Noor cares about the angry share: with the formula of 'From a business goal to an ML task' (reviewed late orders × share caught × drop in the angry share), the share caught measured on the exam (76 of 672 = 11.3%) and that page's guess for the drop (from 62.47% to 50%), 6,381 × 0.113 × 0.125 ≈ 90 angry orders avoided, a small fall from 14.73% to about 14.64%, with the guesses said out loud; Sam cares about cost (training takes 82 ms, scoring a day's orders a fraction of a second: the model is almost free, the calls are not). Lead with the number that person decides by.

### 4. The project deep dive

"Tell me about your most significant machine learning project" is the most common question of machine learning interviews: the question banks estimate about 75 interviews out of 100 ask it. It is often the start of a **project deep dive**: the interviewer chooses one project from what you said and asks deeper and deeper questions about it, for 20 to 45 minutes. Think of a mechanic who asks you to open the bonnet of your own car: anyone can say "it runs"; the one who built it can say why each part is where it is.

What the interviewer checks, in the order they usually dig:

| Layer | The question behind it | For the late-delivery model |
|---|---|---|
| 1. The problem | Why did it matter, and to whom? How would you know it worked? | support drowning in "where is my order?"; 62.47% of late orders angry; business metric 14.73% |
| 2. Data and label | Where do the examples come from? What is the label exactly? Which traps? | 96,470 delivered orders; late by the day, not by the minute; shipped orders left out |
| 3. Evaluation | Against what baseline, on which exam, with which score, and why that score? | split by time; baseline 96.39% on the exam; late orders in the riskiest 5% |
| 4. Model | Why this model? What else did you consider? | logistic regression: small, fast, gives a probability; a first bar for stronger models |
| 5. Results | The numbers, before and after, with their price | 76 against 33.6; 82 ms; 2,042 bytes |
| 6. Trade-offs and failures | What went wrong, what surprised you, what would you change? | the label by the minute; the leak of a random split; 0.991 for a wrong map point; probabilities too high in calm months |
| 7. Your part | What did *you* decide? What did tools or other people do? | every decision above, and how AI assistants helped (part 6) |
| 8. Next | What would you do with more time? | calibration, wild values, precision and recall, a stronger model on the same exam |

How to prepare:

- **A one-minute version first,** one sentence per part of STAR (part 5). It is what you say before anyone digs.
- **Five minutes of depth for each layer,** with one number each. A deep dive rewards depth on one project more than a list of ten.
- **Your weak numbers are material, not a secret.** "At the threshold 0.5 it was no better than the baseline, so I scored it the way the team will use it" shows judgment. An interviewer who finds a weakness you hid stops trusting the rest.
- **Say what the project is.** A project of your own, built to learn, on real public data (the Olist orders, 2016 to 2018) and a real server. No customer ever got a warning: the online test is a plan, and you say how you would run it ('From a business goal to an ML task').
- **When you do not know, say how you would find out.** "I have not measured that; I would compare the late share of the riskiest 5% month by month."

### 5. The project story in STAR form

The **STAR method** ('Review: talking to a model') tells a story about your work in four parts: **Situation** (where, what was wrong, why it mattered), **Task** (what you had to achieve), **Action** (what *you* did: three or four decisions, each with its reason; the longest part) and **Result** (what changed, as numbers, with the price, and what you learned). For a project story, each part has a job:

- **Situation, with one business number.** "Support answered hundreds of 'where is my order?' messages a week; 6.77% of orders arrived late, and 62.47% of those ended with one or two stars."
- **Task, with the constraint.** "The team could call one customer in twenty, so they needed a ranked list each morning, and an honest answer to whether it beats picking at random."
- **Action, decisions and not activities.** "I wrote a model" is an activity. "I compared the days and not the minutes, because the promised date has no time, and the minute comparison counted 1,292 on-time orders as late" is a decision with its reason.
- **Result, with the price and the limits.** "76 late orders among the riskiest 930 of the exam, against about 34 at random; training took 82 ms. It still misses most late orders, and its chances run high in calm months, so calibration is next."

A strong action and a weak one, side by side:

| Weak | Strong |
|---|---|
| "We split the data into train and test." | "I split by time, at 1 June 2018, because the model will be used on future orders. I measured what a random split would have done: half of the training orders lay in a test order's future, and a rule that cannot work in real life caught 231 late orders, against 0." |
| "We got 96% accuracy." | "The accuracy at 0.5 equaled the baseline, 96.39%, so I scored what the team will use: the late orders among the riskiest 5%." |

**Draft 1, on purpose.** The model of this phase is small and weak, and that is fine for a first story: what an interviewer hears is a person who knows exactly how weak it is and why. Later phases make the model stronger and the story better; rewrite the file after each of them, and keep the old drafts. The phase *Stories and leadership*, near the end of the course, builds the whole story bank.

### 6. AI-assisted work

An **AI assistant** is a language model that helps you work: a chat window, a helper inside your code editor, or an **agent** (an assistant that reads files and runs commands by itself). **AI-assisted work** is work in which such an assistant does some of the steps, and you stay responsible for the result. "How do you use AI tools in your work?" is asked in about 15 machine learning interviews out of 100, say the question banks, and in 35 out of 100 at Meta. The interviewer listens for **judgment**: what you hand over, how you check it, and where you do not use it. "I use it for everything" and "I never use it" are both weak answers.

**What people commonly hand over:** a first draft of tests, the routine code around an idea, an explanation of an error message, a first look at an unfamiliar library, a quick prototype to compare two options, turning notes into a clear page. What they keep: decisions that need the business (what "late" means, which mistake costs more), and anything they could not check.

**How to check what it gives you,** four habits, each with an example from this phase:

1. **Run it, with tests written first.** Code you have not seen run is not working code. Simon Willison, a programmer who writes about using language models for code, puts it as: "the one thing you absolutely cannot outsource to the machine is testing that the code actually works". The six broken versions of two sum in 'Drill: two numbers that add up' show the habit: tests are good only if they fail on wrong code.
2. **Compare it with the documentation of the version you installed.** An assistant learned from text up to a date, its **knowledge cutoff**; libraries change after it. In scikit-learn 1.10, the version this project pins, the setting `alpha` replaces the older `C` of logistic regression ('The first model, end to end'); an assistant whose knowledge stops before 1.10 will write `C`. The loader of 'The first prediction' was checked the same way: pandas' documentation says `read_sql` supports only SQLAlchemy, ADBC and SQLite connections.
3. **Never take a number from it.** A speed, a memory size or a score comes from a run on your own machine, with the command next to it. This course's own rule: "measure, do not remember".
4. **Check the important things twice, independently.** The label `late` was counted in Python and again in SQL: 6,534 both times. An assistant's answer is one count; your check is the second.

**What never goes to an outside service:** secrets (the database password in the file `.env`) and personal data (customers' addresses and purchases). An assistant that runs on your own server, like the Qwen3 model of phase 00, changes where the data goes, not the need to check its answers.

**The shape of a good answer,** about one minute: **what for** (two or three kinds of work), **how I check** (two habits, with an example), **one failure I caught** (what it got wrong, how I noticed, what I changed so that it cannot happen again), **where I do not use it**. A failure caught is the strongest part, because it proves the checking is real. If this course was built with AI agents for you, its rules file `CLAUDE.md` records two such failures: language models put the right answer of a quiz on B far too often, so a script now chooses the letters at random and checks them; and the first drafts were too advanced for the reader and had to be rewritten. Use them only if they match your own memory, in your own words.

**In the coding round itself.** Some companies now run rounds with an assistant at hand, in which you are scored on your judgment, not your prompts: the phase *The coding rounds* has two such drills, 'With an assistant: fix a repository you do not know' and 'With an assistant: add a feature'.

### Key terms

| Term | Meaning |
|---|---|
| **Stakeholder** | A person who is affected by a system or decides about it without building it, such as Leo, whose agents call customers from the model's list |
| **STAR method** | A way to tell a story about your work in four parts: Situation, Task, Action (your decisions and their reasons), Result (numbers, price, what you learned) |
| **Project deep dive** | An interview in which one of your projects is questioned layer by layer, from the problem to the data, the evaluation, the model, the results, the failures and your part |
| **One-minute version** | A short form of a project story, one sentence per part of STAR, said before anyone digs |
| **AI assistant** | A language model that helps you work: a chat, a helper in the code editor, or an agent that reads files and runs commands |
| **AI-assisted work** | Work in which an AI assistant does some of the steps and you stay responsible for the result, by checking everything it gives you |
| **Knowledge cutoff** | The date up to which a language model learned from text; changes after it, such as a renamed setting of a library, are unknown to it |
| **The loop of a model** | Goal, action, label, baseline, look and split, features, train, score next to the baseline, save, load and predict, watch |

### Common mistakes

- Calling a model good from its accuracy alone. On our exam, doing nothing scores 96.39%, the same as the model at 0.5.
- Explaining a model to a stakeholder by how it is built ("a logistic regression on standardized features") instead of what to do with it and how far to trust it.
- Giving a stakeholder a percentage of a ranking instead of their own unit: calls, customers, days.
- Leaving out what the model cannot do. Leo's agents would find out on the first morning that most late orders are not on the list.
- A project story with "we" all the way, with activities instead of decisions, or with a result that has no number and no price.
- Hiding the weak numbers. An interviewer who finds them stops trusting the rest; told by you, they show judgment.
- Presenting a learning project as a job, or an online test as done. Say what it is: the work and the numbers are real; the warnings were never sent.
- "I use AI for everything" or "I never use it". The question is about judgment: what, how you check, where not.
- Taking a number, a setting name or a library's behavior from an assistant without checking it against a run or the documentation of your version.
- Pasting secrets or customer data into an outside service.

### Read more

- MIT Career Advising, [*Using the STAR method for your next behavioral interview*](https://capd.mit.edu/resources/the-star-method-for-behavioral-interviews/): the four parts, with a worksheet.
- Tech Interview Handbook, [*Behavioral interview questions*](https://www.techinterviewhandbook.org/behavioral-interview-questions/): the questions companies ask most often, "tell me about a project" among them.
- Simon Willison, [*Here's how I use LLMs to help me write code*](https://simonwillison.net/2025/Mar/11/using-llms-for-code/) (March 2025): an experienced programmer's habits, among them "account for training cut-off dates" and "you have to test what it writes!".
- Martin Zinkevich, [*Rules of Machine Learning*](https://developers.google.com/machine-learning/guides/rules-of-ml): rules from Google's practice; the first ones (launch simple, design the metrics first) are the decisions of this phase, and good material for a deep dive.
- The paper of this phase, Pedro Domingos, [*A Few Useful Things to Know About Machine Learning*](https://homes.cs.washington.edu/~pedrod/papers/cacm12.pdf) (2012): reread its lesson "It's generalization that counts" before telling your story; the split by time is that lesson in practice.

## Practice

In a Review, what you write goes into the `interview/` folder (the place for everything you prepare for the interview itself). Three files are ready for you, with headings, the facts measured in this phase (each with the page it comes from) and short prompts in *italics* where you write. They are Markdown files: plain text with a few marks, such as `#` for a heading. Open them in your editor. Write short notes; use only true facts about yourself, and only the measured facts about the project.

Ten minutes for three exercises is tight on purpose: write notes, not finished texts. You say the project story out loud in the interview questions, and you come back to polish all three files after later phases.

### 1. Explain the first model in one minute (3 min)

Open [`interview/explain-the-first-model.md`](../../interview/explain-the-first-model.md). The listener is one of Leo's agents, who has never written code.

1. Under **Who is listening**, write one line about a real person who has never programmed.
2. Under **My explanation**, write the four parts in a sentence or two each: what the list does for them, how it learned, how good it is in their units (about 8 useful calls in 100 against about 4 at random), what it cannot do and what they should do about that. **120 to 180 words.**
3. Fill in **My analogy** (the nurse of theory part 3, or a better one of yours).

To count the words of your explanation (`sed -n '/A/,/B/p' file` prints the lines from the one that matches A to the one that matches B; `|` passes them on; `wc -w` counts the words; subtract about 45 for the headings and the guiding text if you left it in):

```bash
sed -n '/^## My explanation/,/^## My analogy/p' interview/explain-the-first-model.md | wc -w
```

### 2. The first draft of your project story (4 min)

Open [`interview/stories/the-late-delivery-model.md`](../../interview/stories/the-late-delivery-model.md). Under each part of STAR (Situation, Task, Action, Result), the facts of this phase are listed with their pages.

1. **Situation** and **Task**: one or two sentences each, with one number (theory part 5 has examples; write your own words).
2. **Action**: pick three of the five decisions listed, and write each with its reason, starting with "I".
3. **Result**: the 76 against 33.6, the price, the limits, and one sentence of what *you* learned or what surprised you. Only you can write that sentence.
4. Leave **The one-minute version** and **What they will dig into** for later; you need them for the deep dive, not for today.

### 3. How you use AI assistants (2 min)

Open [`interview/stories/how-i-use-ai-assistants.md`](../../interview/stories/how-i-use-ai-assistants.md). In a line or two each, write: which assistants you really use and for what; the two checking habits you really have; **one failure you caught** (the file lists two from this repo's `CLAUDE.md`, to use only if they match your memory); and where you do not use one. If you have never used an assistant for some kind of work, do not write that you have.

### 4. Say the explanation out loud (1 min)

Start a timer on your phone and say the explanation from step 1 to an imaginary agent of Leo's. Then go through the **Checklist** in the file: if a word of jargon slipped in ("probability", "feature", "threshold"), swap it now. Write the seconds into the **Versions** table.

### What you built

- [`interview/explain-the-first-model.md`](../../interview/explain-the-first-model.md): your one-minute explanation of the late-delivery model for someone who has never programmed, with its picture, its number in their units, its limits and a checklist
- [`interview/stories/the-late-delivery-model.md`](../../interview/stories/the-late-delivery-model.md): draft 1 of your project story in STAR form, with the measured facts and the layers a deep dive will dig into
- [`interview/stories/how-i-use-ai-assistants.md`](../../interview/stories/how-i-use-ai-assistants.md): your answer about AI-assisted work: what for, how you check, a failure caught, where not

**For the product:** nothing new in the code. What you have now is the first complete loop of a model: a label written in code, a baseline, an exam split by time, three inputs, a pipeline trained in 82 ms, a model file, scores next to the baseline, and the business reason behind it, the angry share of 14.73%. Every later machine learning phase improves one step of this loop.

## Quiz after

These questions cover the whole phase and this page's new material. Some join two pages, and most use the numbers we measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **baseline** "every order arrives on time" scores 96.39% on the exam (the 18,603 orders bought from 1 June 2018 on, 672 late). A **probability** is a number from 0 to 1 that says how likely something is; the **threshold** is the probability above which the model says "late" (0.5 by default). A **stakeholder** is a person affected by a system who does not build it. **STAR** is Situation, Task, Action, Result. A **pipeline** is scikit-learn's chain of steps trained with one `fit`. An **A/B test** compares two random groups of customers that differ in one thing only. A **batch** is many examples scored together in one call.

**1.** Leo asks: "Your model is right on 96.39% of the exam orders. Can my team trust it?" Which answer fits the whole phase?

- A. Yes: 96.39% is higher than the 93.23% that the baseline scored on all orders
- B. Not as a yes/no machine: "always on time" scores the same 96.39% on the same exam and catches none of the 672 late orders, and at 0.5 the model called only 3 orders late. Its value is the ranking: 76 late orders among the riskiest 5%, against 33.6 at random
- C. No: a model whose accuracy equals the baseline has learned nothing and should be thrown away
- D. Yes: the exam was never seen during training, so any score on it can be trusted

**Your answer:**

**2.** Which explanation for Leo's agents, who have never programmed, follows theory part 3?

- A. "It is a logistic regression on three standardized features with a threshold of 0.5; its top 5% by probability catches 2.3 times as many late orders as random."
- B. "It knows which orders will be late. Call the customers on the list and tell them their parcel is delayed."
- C. "It is very accurate, 96%, so you can trust the list."
- D. "Think of a nurse who sends the likeliest serious cases in first. Each morning the list puts first the orders that look most like the late ones of the past: far away, heavy, a short promise. Of 100 calls from the top, about 8 reach a customer whose parcel will really be late; picking at random, about 4. It misses most late orders, so keep answering 'where is my order?' as today. Does that work for your team?"

**Your answer:**

**3.** Which **Result** of your STAR project story is the strongest?

- A. "The result was good, and the team was happy with it."
- B. "Among the 930 riskiest exam orders, 76 were late, against about 34 at random, for 82 ms of training. It still misses 596 of the 672 late orders, and its chances run high in calm months, so calibration is my next step."
- C. "We used scikit-learn, pandas and PostgreSQL."
- D. "The model reached 96.39% accuracy."

**Your answer:**

**4.** In a deep dive, the interviewer asks: "Why didn't you split the data at random, like most tutorials?" Which answer uses what you measured?

- A. Orders happen in time and the model is used on future orders. With a random split, half of the training orders lay in a typical test order's future, and a rule that reads its week's outcomes caught 231 late orders, against 0 after the split by time. The split by time also showed that the exam is calmer: 3.61% late against 7.53% in training
- B. A random split gives a smaller test set
- C. scikit-learn's `train_test_split` cannot shuffle rows
- D. A random split gives exactly the same score, so the choice does not matter

**Your answer:**

**5.** An AI assistant suggests filling the gaps with the median of all 96,470 orders and scaling the whole table before the split, "to keep the code simple". What do you do?

- A. Accept: the median hardly changes, so it cannot matter
- B. Accept, and fill the gaps with 0 instead, which is simpler still
- C. Refuse, and say why: values computed on all orders let the exam shape the model (leakage). Inside the pipeline, `fit` learns the medians, averages and spreads from the 77,867 training orders only, and they travel with the model file to every new order
- D. Ask the assistant whether its code leaks, and follow its answer

**Your answer:**

**6.** Noor asks: "If Leo's team calls the riskiest 5% and the warning works, how much will my 14.73% fall?" Use the formula of 'From a business goal to an ML task' (reviewed late orders × share caught × drop in the angry share), with 6,381 reviewed late orders, the share caught measured on the exam (76 of 672, 11.3%) and that page's guess for the drop (from 62.47% to 50%, 0.125).

- A. To about 7%: the model halves the anger
- B. About 90 angry orders avoided (6,381 × 0.113 × 0.125), so from 14.73% to about 14.64%; and you say which numbers are guesses (the drop, and that three calm exam months stand for a whole year), for an A/B test to replace
- C. To 0%, because every late customer is warned
- D. It cannot be estimated in any way before the launch

**Your answer:**

**7.** Leo's team needs the list once each morning, and in 2018 the shop had about 222 orders a day. Scoring one order alone took 1.84 ms; one order in a batch of 18,603, 0.17 µs (microseconds, millionths of a second). Which way of serving fits, and why?

- A. An online service that answers at each purchase, because online is always better
- B. A bigger model on a graphics card, because 1.84 ms is too slow
- C. Score each order alone at the moment it is bought, so that the fixed cost of a call is paid 222 times a day
- D. A daily batch: score all open orders together each morning. Even at 1.84 ms each, 222 orders take under half a second, and in a batch the fixed cost of a call is shared

**Your answer:**

**8.** In the deep dive: "Your model finds 2.3 times as many late orders as chance. How sure are you?" Which answer uses the questions of 'How to read a paper' honestly?

- A. "Compared with a random pick on the same exam (33.6). The exam is three calm months, 18,603 orders with 672 late, never used to train or to choose the inputs. 76 is one count on one period, so I would not quote more than 'about two times', and I would check it on later months before promising it."
- B. "Very sure: 2.3 is a big number."
- C. "Sure, because the model reached 96.39% accuracy."
- D. "I tried several models and kept the one with the best exam score, so it is the best possible."

**Your answer:**

**9.** "How do you use AI tools in your work?" Which answer shows the judgment interviewers listen for?

- A. "For everything: it is faster than me, so I rarely read what it writes."
- B. "Never: AI tools make mistakes."
- C. "I hand it first drafts of tests, routine code and explanations of error messages. I run everything it writes, with my tests written first; I check settings against the documentation of the version I installed; and I never take a number from it. Once it [a failure I caught, and what I changed]. Decisions about the label and the metric, and any customer data, stay with me."
- D. "I ask the assistant to check its own code, and if it says the code is right, I ship it."

**Your answer:**

**10.** The set search took 10.1 ms on 100,000 orders, and the best straight line through the three sizes on a log-log chart (both axes as logarithms) had a slope, the exponent k, of 1.16. What did 'How fast is your code?' predict for a million orders, and why a little more than ten times?

- A. About 10 ms: a set lookup is O(1), so the number of orders does not matter
- B. Exactly 101 ms: O(n) means exactly ten times
- C. About 150 ms (the line gave 154 ms): with k = 1.16, ten times the orders take about 10^1.16 ≈ 14 times as long, because caches and fixed costs push the measured exponent above 1. Still linear, and far from the two loops' 12 hours
- D. About 1 s: a hundred times, because the set search is quadratic

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

Start with question 1, the one of this iteration: open your draft in [`interview/stories/the-late-delivery-model.md`](../../interview/stories/the-late-delivery-model.md), start a timer, and tell the story out loud in about two minutes. Then ask yourself two of the deep-dive questions listed at the end of the file, and answer each in under a minute. Compare with the [model answers](#answers-interview-questions).

A few words that appear below:

- **Deep dive:** an interview in which one of your projects is questioned layer by layer.
- **Stakeholder:** a person affected by a system who does not build it, such as Leo or Noor.
- **STAR:** Situation, Task, Action, Result.
- **Baseline:** the simplest sensible prediction, here "every order arrives on time".

### Behavioral and deep dive

**1. Tell me about your most significant machine learning project.**

*STAR, about two minutes: the business number, the constraint, three decisions with their reasons, the result next to chance with its price and its limits. Then be ready to go deeper on any layer.*

**2. Explain your model and its results to someone who has never programmed.**

*What it does for them, one picture, one number in their units, what it cannot do, what to do with it. About one minute.*

**3. How do you use AI tools in your work?**

*What for, how you check, one failure you caught, where you do not use them. Only what is true for you.*

**4. How sure are you of your result, and how would you check it?**

*Compared with what, on which data, how many late orders, was anything tuned on the exam, what would repeat it.*

**5. What went wrong in this project, or surprised you?**

*Something you caught with a measurement: the label by the minute, the leak of a random split, a confident prediction for a wrong map point.*

**6. Why did you start with such a simple model, and what would you do next?**

*The baseline first, then the simplest model that gives a probability; next steps tied to measured weaknesses.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| ML 165 | Explain a model and its results to a non-technical stakeholder. | [Interview question 2](#answers-interview-questions), [Theory, part 3](#3-explaining-a-model-to-someone-who-does-not-build-it) and [Practice, step 1](#1-explain-the-first-model-in-one-minute-3-min) |
| ML 471 | Tell me about your most significant machine learning project, in depth. | [Interview questions 1, 4, 5 and 6](#answers-interview-questions), [Theory, parts 4 and 5](#4-the-project-deep-dive) and [Practice, step 2](#2-the-first-draft-of-your-project-story-4-min) |
| ML 482 | How do you use AI tools in your work? | [Interview question 3](#answers-interview-questions), [Theory, part 6](#6-ai-assisted-work) and [Practice, step 3](#3-how-you-use-ai-assistants-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 027 | [Review: the whole loop, small](phase-02-first-model/027-review-the-whole-loop-small.md) | Review | 6/10 | 9/10 | 2027-01-29 |
```

2. Nothing about the product was measured in this iteration (the numbers on this page were measured on the earlier pages of the phase), so there is no row for the [scoreboard](../../docs/scoreboard.md).

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your three new files in `interview/`:

```bash
git add -A
git commit -m "Iteration 027: review of phase 02, model explanation, project story, AI assistants"
git push
```

**Phase 02 is over.** You can now turn a business wish into a prediction task with a label and a ladder of metrics, look at a dataset before modeling, set an exam by time, train a small model in a pipeline, score it honestly next to the baseline, save it and use it from another program, measure how fast code grows, solve a coding puzzle out loud with tests, read a paper in three passes, and tell the whole story in two minutes. If a quiz score was low on this page, the answers say where each idea was taught: reread that part before you move on.

**Next: Phase 03, [*Ask the documents*](../phase-03-rag-basics/README.md).** The course turns back to the AI assistant: a language model knows nothing about Orbit's handbook, so it can only guess. It starts with 'What RAG is, and the simplest one', which finds the right page first and hands it to the model with the question.

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'The first prediction', theory part 5. "Always late" calls every order late, so it catches all 6,534 late ones and wrongly warns the 89,936 that arrive on time: 93 wasted warnings in every 100. That is why its accuracy is 6.77%, and why a count of late orders caught is always read next to the orders called late.
*Why not the others:* A: scikit-learn has no such rule; the problem is the wasted warnings, not a limit of the library. C: it catches all of them, by calling everything late. D: it looks at nothing at all, not even the delivery date.

**2. C.** Taught in 'The first prediction', theory part 6. A library needs other libraries, its dependencies, and those may need others again. The lock file pins the exact version of every package that is installed, so it gained pandas, scikit-learn, and six that they pull in: python-dateutil, scipy, joblib, cloudpickle, threadpoolctl and narwhals.
*Why not the others:* A: uv installs each package once. B: `uv add` keeps the versions already locked; upgrading is a separate request. D: each is one package; the extra six are other projects.

**3. A.** Taught in 'Look before you model', theory part 2. `isna()` makes a table of True (empty) and False (filled), and `.sum()` counts the Trues per column, because Python counts True as 1. The 14 are delivered orders whose approval was never recorded: the "unknown" kind of blank.
*Why not the others:* B: a 0 is a value, not an empty cell; `isna()` is False for it. C: all 14 orders were delivered; their approval time is missing, not the approval itself. D: that is `orders.sum()`, which adds the values.

**4. D.** Taught in 'Look before you model', theory part 4. With a rare class, what you want to measure (how many late orders a model catches) rests on the late orders in the exam. 2,000 × 0.0361 ≈ 72 late orders, so one more or one fewer caught would move the result by more than one percent of them. The 672 late orders of our exam are enough to measure, and a reason not to make it much smaller.
*Why not the others:* A: scikit-learn has no minimum size. B: the late share of a smaller exam taken from the same months would be about the same; the problem is the count. C: memory is no issue at this size.

**5. C.** Taught in 'The first model, end to end', theory part 5. (1,200 − 608.58) ÷ 591.79 = 591.42 ÷ 591.79 ≈ 1.0: "one spread above the average distance". The order to Recife, 2,130 km, became 2.57 in the same way.
*Why not the others:* A: a negative value would mean shorter than the average; 1,200 km is longer. B: 0.5 would be about 904 km. D: 2.0 would be about 1,792 km.

**6. A.** Taught in 'The first model, end to end', theory part 6. The model gives a high probability to very far orders, and a wrong map point made this one look extremely far. Its sureness says nothing about whether the input is true. Such wild values are found when you look at the data ('Look before you model' noted 4 orders above 4,000 km) and treated later in 'Gaps and wild values'.
*Why not the others:* B: one order cannot show that a model works, and this one was sure for a reason that is false. C: probabilities are never "always right"; this model's are even too high on the exam on average. D: the distance was there; it was wrong, not missing.

**7. A.** Taught in 'From a business goal to an ML task', theory part 6. The formula is the plan; only 6,381 is a measurement. The two other numbers are guesses, marked as **assumptions**, so that Noor knows what is known and what is hoped, and an A/B test can later replace them with measurements.
*Why not the others:* B: the share caught and the drop were not measured; no warning was ever sent. C: a sizing under friendly guesses is not a promise. D: accuracy is not the share of late orders caught; on the exam it is the same as the baseline's.

**8. D.** Taught in 'How fast is your code?', theory part 3. `perf_counter()` counts in nanoseconds on our server, only moves forward and cannot be set back; the wall clock can be corrected while you time, and a short timing would then be wrong, even negative.
*Why not the others:* A: both are fast to call; the point is precision and steadiness. B: `perf_counter()` measures the time that passed, including any time other programs took from ours; that is why the page repeats timings and takes the median. C: they are two different clocks.

**9. B.** Taught in 'Drill: two numbers that add up', theory part 3. Numbers with a decimal point are stored in binary, so 0.1 and 0.2 are stored as values very close to them, and their sum is 0.30000000000000004. A test `a + b == total` could then miss a real pair of payments. Whole cents (10 + 20 == 30) are exact, as the database's `numeric` prices are.
*Why not the others:* A: the reason is exactness, not memory. C: a dictionary can hold such numbers as keys; the sum is the problem. D: Python keeps the decimals; it does not round them away.

**10. D.** Taught in 'How to read a paper', theory parts 1 and 3. Peer review is a filter, not a guarantee: reviewers read and judge, but rarely have the time or the data to repeat the experiments. So a published claim still meets the reader's questions: compared with what, on which data, was the test data kept apart, how big is the gap against the noise, would it hold here.
*Why not the others:* A: reviewers rarely repeat experiments. B: no review can promise that a method works on data it never saw; Kenji's two lost weeks came from exactly that. C: peer review does filter out much weak work; it is just not a proof.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** Theory part 2, points 3 and 7, and 'The first model, end to end'. On the exam, doing nothing scores 96.39% and the model at the threshold 0.5 scores 96.39% too (17,932 right instead of 17,931). The useful part is the ranking: Leo's team calls the riskiest 5%, and 76 of those 930 orders were late, against 33.6 for a random pick.
*Why not the others:* A: 93.23% is the baseline on all orders; on the exam it is 96.39%, the same as the model. C: the probability ranks the orders usefully even though the yes/no answer is not; throwing it away would lose the 2.3 times. D: an unseen exam makes the score honest, not good; it must still be compared with the baseline.

**2. D.** Theory part 3. It starts with what the list does for them, keeps one picture (the nurse), gives one number in their units next to chance (8 calls in 100 against 4), says what it cannot do and what to do about it, and ends with a question.
*Why not the others:* A: correct, and lost on the listener at "logistic". B: it claims the model *knows*, so agents would tell customers on time that their parcel is late, 854 of 930 times. C: 96% is the score of doing nothing, and it gives the agents nothing to act on.

**3. B.** Theory part 5. It has the result next to chance, the price, the honest limits and what comes next, all in numbers. An interviewer can ask about every part of it.
*Why not the others:* A: no number, nothing to ask about. C: tools are not a result. D: 96.39% is exactly the baseline's accuracy on the exam, so it says nothing, and an interviewer who knows will ask.

**4. A.** Theory part 4, layer 3, and 'Look before you model', theory parts 8 and 9. The answer gives the reason (the model is used on the future), the measurement of what a random split would have done (50.0% of training orders in a test order's future; 231 against 0), and a finding the time split made visible (the calmer exam).
*Why not the others:* B: the page chose the same size for both splits (18,603). C: it shuffles by default (`shuffle=True`); that is the problem. D: the cheating rule scored very differently after the two splits.

**5. C.** Theory part 6 (check what it gives you) and 'The first model, end to end', theory part 5. Computing fill values or scaling on all orders lets the exam leak into the model. The pipeline exists to prevent that, and to carry the same values to new orders. Saying "no" with the reason is the judgment the AI question is about.
*Why not the others:* A: "it hardly matters" is a guess, not a measurement, and the habit breaks the rule of an honest exam. B: a distance of 0 claims the seller lives next door ('Look before you model'). D: the assistant's own opinion of its code is one more answer to check, not a check.

**6. B.** Theory part 3 (different stakeholders, different numbers) and 'From a business goal to an ML task', theory part 6. 6,381 × 0.113 × 0.125 ≈ 90 angry orders avoided; (14,533 − 90) ÷ 98,673 ≈ 14.64%. A small fall, because the list catches only about one late order in nine, and late orders are only 27.4% of the angry ones. Saying which numbers are guesses keeps it honest.
*Why not the others:* A: the late orders are only 27.4% of the angry ones, so even a perfect answer to lateness could not halve the anger. C: the riskiest 5% hold 76 of 672 late orders, not all of them. D: it can be estimated, as long as the guesses are said out loud.

**7. D.** 'From a business goal to an ML task', theory part 7 (serving), and 'The first model, end to end', theory part 4. A list each morning is a batch job by nature, and the job is tiny: 222 × 1.84 ms = 0.41 s even one by one, and much less together, because the fixed cost of each call (checking the table, its columns and types) is paid once.
*Why not the others:* A: online serving costs more to build and run, and Leo needs a morning list, not an answer at each click. B: the slow part is the fixed cost of a call, not the model; a graphics card would not help a model this small. C: that pays the fixed cost 222 times for no gain.

**8. A.** Theory part 2, point 9, and 'How to read a paper', theory part 3. It names the comparison (chance on the same orders), the data (one calm period), the size (672 late orders), confirms nothing was tuned on the exam, rounds to what the evidence carries, and says how to check it again.
*Why not the others:* B: "big" is not evidence; the question is how big against the noise. C: the accuracy equals the baseline's, so it says nothing about the ranking. D: keeping the best of several on the exam is the multiple-testing trap: its score would be too optimistic.

**9. C.** Theory part 6. It names what is handed over, how it is checked (run, tests first, the documentation of the installed version, no numbers taken on trust), a failure caught, and what stays with the person. The bracket is for a true story of your own.
*Why not the others:* A: not reading what it writes means nobody checks it. B: refusing every tool is not judgment either; the question is how to use them safely. D: an assistant judging its own code is not an independent check.

**10. C.** 'How fast is your code?', theory part 4. On a log-log chart the growth is a straight line, and its slope is the exponent: ten times the size multiplies the time by 10^k. With k = 1.16 that is about 14 times, so about 150 ms; the line through all three sizes gave 154 ms. Caches (the set of a million ids does not fit into the processor's fast memory) and fixed costs make the measured k a little above 1, and it still reads as linear.
*Why not the others:* A: one lookup is O(1) on average, but the search does one lookup per order, so it grows with the orders. B: big O counts steps, not milliseconds; measured times grow a little faster than exactly ten times. D: that is the growth of the two loops, O(n²); the set search is O(n).

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The project numbers below are real, from the pages of this phase. Where an answer is about the person (their background, their tools, a failure they caught), it uses a made-up person, Alex: never borrow Alex's facts, use your own.

#### 1. Tell me about your most significant machine learning project.

A STAR answer of about two minutes, from the work of this phase (say that it is a project of your own):

- **Situation:** In a project of my own, built on the real orders of a Brazilian marketplace (about 96,000 delivered orders from 2016 to 2018), the support team answered hundreds of "where is my order?" messages a week. 6.77% of orders arrived late, and 62.47% of the late ones ended with a one- or two-star review, against 9.31% of the orders on time.
- **Task:** The team could call about one customer in twenty before the promised day. My task was a first model, end to end, that ranks each day's orders by their risk of being late, and an honest answer to whether it beats picking at random.
- **Action:** I made four decisions. I wrote the label down as code and compared days, not minutes, because the promised date has no time: by the minute, 1,292 orders kept on the promised day would have counted as late. I scored the baseline first: "always on time" is right 93.23% of the time and finds nothing, so accuracy alone was useless. I split by time at 1 June 2018, because the model will meet future orders, and measured what a random split would have done: a rule that cannot work in real life caught 231 late orders, against 0. And I put the gap filling and the scaling inside one pipeline with a logistic regression, so that everything is learned from the training orders and travels with the model file.
- **Result:** On the 18,603 exam orders, its yes/no answers at 0.5 were no better than the baseline, so I scored what the team will use: among the 930 riskiest orders, 76 were late, against about 34 at random, 2.3 times as many. Training took 82 ms and the model file is 2 kB. It still misses most late orders, and its probabilities average 9% on the exam while 3.6% were late, because it learned in stormier months. What I learned: decide how you will score a model from how it will be used, before you train it.

What to notice: a number in every part; decisions with reasons; the weak numbers said by the speaker, not found by the interviewer; the honest frame ("a project of my own"). Expect the follow-ups of questions 4 to 6.

#### 2. Explain your model and its results to someone who has never programmed.

About 150 words, for one of Leo's agents:

> Each morning you will get a list of today's orders, with the ones most likely to arrive late at the top. Think of the nurse at the door of an emergency room: she cannot know who is seriously ill, but she looks at a few signs and sends the likeliest cases in first. Our list looks at a few signs too: how far the parcel travels, how heavy it is, and how many days we promised. It learned them from about 78,000 old orders whose ending we know.
>
> How good is it? Of 100 calls from the top of the list, about 8 reach a customer whose parcel will really be late. Picking customers at random, you would reach about 4. So it doubles your useful calls, but it misses most late orders, and most people you call will get their parcel on time. So say "might be late", not "is late", and keep answering "where is my order?" as today. Does that work for your team?

Why each part is there: what it does for them comes first; one picture, kept; one number in their units next to chance; what it cannot do and what to do about it; a question at the end. No "model", "probability" or "threshold". For Noor the same model leads with the angry share (about 14.73% to 14.64% under stated guesses), for Sam with the cost (almost nothing to run; the calls are the cost).

#### 3. How do you use AI tools in your work?

The shape: **what for, how I check, one failure caught, where not.** About one minute.

**An example from Alex, not from you.** Every fact about Alex's tools and failures is invented:

> I use an assistant in my editor and a chat, mostly for three things: a first draft of tests, the routine code around an idea, and explaining an error message I have not seen. I check everything in two ways. I run it, with my own tests written first, and I compare any library setting with the documentation of the version I have installed, because assistants learned from older text. Once an assistant wrote `C=1.0` for a logistic regression; in our scikit-learn version that setting is deprecated and replaced by `alpha`, and the warning in my test run showed it. And I never take a number from it: speeds and scores come from my own runs. What I do not hand over: the definition of the label and the metric, which need the business, and anything with customer data or passwords.

Follow-ups to expect: "Which tool, and why that one?", "How do you know the tests it wrote are good?" (break the code on purpose: the mutants of 'Drill: two numbers that add up'), "Would you use it in our coding round?" (yes if allowed, checking everything, and saying so).

#### 4. How sure are you of your result, and how would you check it?

- **Compared with what:** a random pick of the same size on the same exam orders: 33.6 late orders expected, 76 found.
- **On which data:** one exam, the 18,603 orders of June to August 2018, 672 of them late. A calm period (3.61% late against 7.53% in training), so the model's probabilities run high there (8.96% on average).
- **Was anything tuned on the exam?** No: the inputs were chosen from what the training orders showed, and only one model was scored on the exam. Keeping the best of several on the exam would make the score too optimistic.
- **How big against the noise:** 76 is one count on one period; I would say "about twice as good as chance", not "2.3".
- **How I would check it:** the same count month by month inside the exam, and again on a later period; later in the course, scores that cover the whole ranking (ROC-AUC) and a validation set for choosing between models.

#### 5. What went wrong in this project, or surprised you?

Pick one, tell it in STAR form, and end with what you changed:

- **The label by the minute.** The promised date is stored as midnight, so comparing minutes counted every parcel that came on the promised day as late: 7,826 instead of 6,534. I compared days instead, and counted the label a second way, in SQL, to be sure.
- **The leak of a random split.** A rule that reads the outcomes of the same week caught 231 late orders after a random split and 0 after the split by time. It taught me to measure a leak instead of arguing about it.
- **Sure for a wrong reason.** The surest exam order, 0.991, had a seller 8,678 km away, more than the width of Brazil: a wrong map point. Confidence is not correctness; wild values need treating before a model sees them.

#### 6. Why did you start with such a simple model, and what would you do next?

- **Why simple:** the baseline first, then the simplest model that gives a probability. A logistic regression trains in 82 ms, fits in a 2 kB file and is easy to explain; it set the first real bar (76 late orders in the riskiest 5%) that a stronger model must beat on the same exam. Starting complex would hide whether the data, the label and the scoring work.
- **Next, each tied to a measured weakness:** the probabilities run high in calm months, so calibrate them ('Is 70% really 70%? Calibration'); wrong map points produce confident nonsense, so treat wild values ('Gaps and wild values'); the yes/no at 0.5 is useless, so choose the threshold from what each mistake costs ('The threshold is a business decision'); and only then a stronger model ('A stronger model takes over'), scored on the same exam, next to the same 76.

---

<!-- nav:start -->
**Previous:** [026 · How to read a paper](026-how-to-read-a-paper.md) · **Next:** [028 · What RAG is, and the simplest one](../phase-03-rag-basics/028-what-rag-is-and-the-simplest-one.md) · [Phase 02: One model, end to end](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant answers from the handbook and shows where it found the answer.* (The whole RAG pipeline, in 5 iterations)
<!-- nav:end -->
