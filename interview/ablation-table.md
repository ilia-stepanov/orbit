# The ablation table: "why this model, and what else did you try?"

Started in iteration 154, *Review: trees and boosting*. In a **project deep dive** (the part of an interview in which you name one project and the interviewer asks deeper and deeper questions about it) one follow-up comes back again and again: "Why did you choose this model, and which alternatives did you try?" The machine learning question bank estimates it at about 40 interviews in 100 (ML 494). The answer that holds up is one table, built before the interview, and two minutes of talk around it.

- An **ablation** is a change to one part of a system (a part removed, replaced or added) with everything else kept the same, and the score measured before and after. The word comes from medicine, where it means removing tissue.
- An **ablation table** lists such changes, one per row: what changed, what it was compared with, what it brought on the data used to choose, what it brought on the final test, and whether the difference is larger than the noise.
- A **baseline** is the simple reference every row is compared with, measured in the same way: the model in use, a one-line rule, or "always predict the most common answer".

This file is the fill-in template. The ladder of all the deep-dive follow-ups is in [`project-deep-dive.md`](project-deep-dive.md); this table is the evidence for its rung 4 ("Which ablations did you run? Why this model?"). Orbit's late-delivery model appears only at the end, as a clearly labeled **worked example**.

## The honest frame

- **Only true rows.** Every row is a run you can show: a command, a notebook, a log. A row you did not run is not "roughly what would happen"; leave it out, or say "I did not test that, and here is how I would".
- **Say what the project is.** A course project is a course project; a team's work is the team's, with your part named ("I ran rows 3 to 6; the baseline was there before me"). The rules of [`project-deep-dive.md`](project-deep-dive.md), *The honest frame*, hold here too.
- **Keep the losers.** The rows that did not help are what make the table believable, and they are usually what the interviewer asks about.

## Seven rules for building it

1. **Row 0 is the baseline**, measured with the same data, split and scoring code as every other row. Without it no number in the table means anything.
2. **One change per row**, and a column that says which row it is compared with. A row that changes the model and adds inputs at the same time cannot say which of the two helped (**like for like**: two models that differ only in the thing being decided).
3. **Two score columns:** the one you chose on (validation, a backtest, cross-validation) and the final test, opened once. A row may look good in the first and bad in the second; both stay in the table.
4. **A range, not two numbers:** for the important rows, the difference from the baseline with a bootstrap range or the spread over seeds or folds. A gain smaller than its range is "not shown", not "a small gain".
5. **The business number next to the model number** (the calls that found a problem, the money, the time to answer), and the cost (training time, latency, size, how hard it is to explain).
6. **The decision under the table**, with the rule that made it, written before the final test was opened, and what would change the decision.
7. **Dead ends in one line each**: what you tried, why it was dropped, so that the interviewer sees the search, not only the path.

## The template

*Copy this block for each project. Fill it from your own runs only. Replace every prompt in italics.*

**Project, in one line:** *what goes in, what comes out, for whom.*

**The data and the split:** *how many rows, from when to when; how the validation and the final test were cut (by time, by user, at random), and why.*

**The scores:** *the score you chose on, the final test's score, the business number; for each, what a higher value means.*

**The rule, written before the final test:** *what a candidate had to show to replace the baseline.*

| # | Change (one at a time) | Against row | Score used to choose | Final test | Difference from the baseline (range) | Business number | Cost | Where it is recorded |
|---|---|---|---|---|---|---|---|---|
| 0 | *Baseline: what was there first, or the simplest sensible model* | | | | | | | |
| 1 | *First change* | 0 | | | | | | |
| 2 | *...* | | | | | | | |
| 3 | *...* | | | | | | | |

**The decision:** *what you kept, by which rule, and what you did with the others (removed, kept as a challenger, kept in the lab).*

**What would change it:** *one or two measurable conditions.*

**Dead ends, one line each:** *what, why it was dropped.*

**Not tested, and how I would test it:** *the obvious alternative you did not run, and the run that would settle it.*

## Saying it out loud (about two minutes)

*Fill the brackets. Read it out loud with a timer; cut until it fits.*

1. **The frame, one sentence.** "I compared [n] alternatives against [the baseline] on [the data and split], choosing on [the score used to choose] and opening [the final test] once."
2. **The path, three or four rows.** "The biggest single gain came from [row], [number] against [number]. [Another row] looked better on [validation] but not on [the test]. [A third row] brought nothing larger than its range."
3. **The decision and its rule.** "The rule, written before the test, was [rule]. [The chosen model] met it / did not meet it, so [decision]."
4. **The honest part.** "What surprised me was [one finding with a number]; the reason, as far as I can tell, is [cause]."
5. **What would change it.** "I would revisit it if [condition]."

Then stop: the interviewer picks the row to dig into.

## The follow-ups this table must survive

| Follow-up | What it checks | Where the answer sits in the table |
|---|---|---|
| "Why not a simpler model?" | That you measured the simple one | Row 0 and the difference column |
| "Was that gain real?" | Noise against signal | The range column |
| "Did the new inputs or the new model help?" | Like for like | The "Against row" column |
| "How did you choose the settings?" | Tuning without fooling yourself | The tuning row, and how the score used to choose was kept apart from the final test |
| "What did you try that did not work?" | That the path was a search | The losing rows and the dead ends |
| "Would you do the same with ten times the data?" | Small and large data | Your learning curve, if you have one, or the rows that changed with more data |
| "What did it cost?" | Judgment beyond the score | The cost column |

## Worked example: Orbit's late-delivery model (a course project)

*This is the course project, built to learn on public data (Olist, a Brazilian marketplace, orders from 2016 to 2018) on the course server; Orbit and its people are made up. Every number was measured in the phase 'Trees, forests and boosting'; the full table, with the command that reads every number from its page, is `uv run python labs/154-review-trees-and-boosting/ablation_table.py`. Use it to see the shape, never as your own job.*

**Project:** for every delivered order, the chance that it arrives after the promised day; the support team calls the riskiest 5% (Leo's list).
**Split:** 96,470 orders. Chosen on March to May 2018 (trained before March) and on a rolling backtest of four blocks of three months; the final exam is June to August 2018 (18,603 orders), opened once per decision.
**Scores:** AUC (the chance that a random late order scores above a random on-time one); Leo's list of 930 calls on the exam, counted fairly when scores tie.
**Rule:** the challenger replaces the logistic regression only if, on the same exam, the paired range of the AUC difference is not entirely below 0, Leo's list does not fall by more than its range, the floors (AUC at least 0.70, Leo's list at least 50) and the behavior tests pass.

| # | Change | Against | Mar-May AUC | Backtest AUC | Exam AUC | Exam minus logistic (95% range) | Leo's list on the exam |
|---|---|---|---|---|---|---|---|
| 0 | Baseline: logistic regression, three inputs | | 0.6604 | 0.6179 | 0.7343 | | 76.0 |
| 1 | One decision tree, depth 5 | 0 | 0.6874 | not run | 0.5701 | −0.1642 (no range) | 69.5 |
| 2 | A random forest of 100 trees | 1 | 0.6926 | not run | 0.5071 | −0.2272 (−0.2513 to −0.2033) | 70.0 |
| 5 | LightGBM, leaves of at least 1,000 orders (the challenger) | 4 | 0.6894 | 0.6222 | 0.5702 | −0.1641 (−0.1842 to −0.1450) | 79.0 |
| 6 | Monotone constraints | 4 | 0.6927 | 0.6194 | 0.6032 | −0.1311 (−0.1497 to −0.1140) | 82.0 |
| 8 | Rich inputs (items, price, the seller's past, states, category) | 7 | 0.7010 | 0.6408 | 0.5918 | −0.1425 (−0.1636 to −0.1206) | 87.0 |
| 10 | The slack input on the logistic regression | 0 | 0.7042 | 0.6412 | 0.6420 | −0.0923 (−0.1055 to −0.0801) | 95.0 |
| 11 | Settings tuned by Bayesian optimization | 5 | 0.6944 | 0.6284 | 0.5866 | −0.1477 (−0.1666 to −0.1295) | 80.0 |
| 12 | A stack of five models | 0, 5, 9, 10 | 0.7233 | 0.6550 | 0.6151 | −0.1192 (−0.1357 to −0.1024) | 86.0 |

(Rows 3, 4, 7 and 9 of the full table are left out here to keep it short; the row numbers are those of the full table.)

**Decision:** the logistic regression stays `@champion`; LightGBM (row 5) is registered as `@challenger` and answers in the shadow of the service ([ADR 0005](../docs/decisions/0005-lightgbm-joins-as-a-shadow-challenger.md)). **What would change it:** a season whose promises stay inside the training range with the challenger ahead in the shadow log by the same rule; an input that wins the backtest and the exam, added through `features.py`; monotone trees that keep their backtest gain and pass the behavior tests.

**Spoken, in about ninety seconds** (with "the project" where the work is the course's; say "I" only for what you ran and checked yourself): "In a course project, a late-delivery model on public marketplace data, the project compared a dozen alternatives against the logistic regression in use, choosing on a rolling backtest of four three-month blocks and opening a summer exam once. Every model with trees in it won the spring: a depth-5 tree 0.687 against 0.660, LightGBM 0.689, a stack of five models 0.723. On the exam every one of them lost, the best tree model by 0.13 of AUC with the whole range below zero. The reason it found: in the summer of 2018 the shop shortened its promises below anything in training, and a tree is a step function that stays flat outside the values it learned, while the line keeps its slope. The rule, written before the exam, said no, so the logistic regression stays in use, and LightGBM answers in the shadow; and the change that came closest on the exam was an input, the promise compared with the usual delivery time for the distance, added to the logistic model: 0.641 on the backtest against 0.618, but still 0.092 below the baseline on the exam, so it was not adopted either. I would revisit it when the promises are back in range, or with retraining often enough that the model sees promises like the ones it scores."

## Practice log

| Date | Project | Rows in the table | Seconds out loud | What the listener asked first | What I could not answer |
|---|---|---|---|---|---|
| | | | | | |
