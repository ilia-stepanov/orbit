# Mock round 7: rapid questions on trees, and the deep-dive question

From iteration 154, *Review: trees and boosting*. Two parts: twelve short questions on decision trees, forests and boosting in seven minutes, said out loud, the way an interviewer checks breadth before going deep; then "Why did you choose this model, and which alternatives did you try?" answered in about two minutes from a table. The layout follows [template.md](template.md), with one row per question, as in [105-metrics-round.md](105-metrics-round.md), the first rapid round on metrics. Read the weakest moments of your last rounds ([105-metrics-round.md](105-metrics-round.md) and [140-data-modeling-round.md](140-data-modeling-round.md)) before you start.

**The rules of the round:**

- Start a timer for 7 minutes: about 35 seconds per question. When a question takes longer, finish your sentence and move on.
- Read each question from the practice of the iteration page, answer out loud, write two or three words in the table below, and go to the next one. Do not look at the model answers until the timer rings.
- A good answer has up to four short beats: **the answer** in one sentence, **why** in one sentence, **one number** (from Orbit's runs if you can: the late-delivery orders, trained before a date and scored on later months), and **one trap** or limit. Then stop.
- If you do not know, say so in one sentence and say how you would find out. Silence scores 0; an honest "I am not sure, here is how I would check" can score 1.

## The round

- **Date:**
- **Kind of round:** machine learning fundamentals, rapid questions on trees and boosting, 12 questions in 7 minutes, out loud; then one deep-dive question, 2 minutes
- **Recorded?** _yes / no_

## Part 1: each question

Score each answer when the timer has rung, against the model answers in *Answers: practice* on the iteration page:

- **2 points:** every "Must say" point, with a correct number or formula, in about 35 seconds.
- **1 point:** the core was right, but a must-say point was missing, a number was wrong, or you went far over time.
- **0 points:** wrong, blank, or so long that the main point was lost.

| # | Question (short) | What I said (two or three words) | Seconds | Must-say points I missed | Score (0–2) |
|---|---|---|---|---|---|
| 1 | How a tree chooses a split | | | | |
| 2 | Why one tree overfits, and the brakes | | | | |
| 3 | What makes a forest's trees differ, what averaging fixes | | | | |
| 4 | What each boosting tree learns; forest or boosting | | | | |
| 5 | Settings that matter; how many trees | | | | |
| 6 | XGBoost, LightGBM, CatBoost in one line each | | | | |
| 7 | Can a tree extrapolate? | | | | |
| 8 | Scaling, missing values, categories | | | | |
| 9 | Which feature importance to trust | | | | |
| 10 | When stacking pays | | | | |
| 11 | When the model must explain itself | | | | |
| 12 | Boosted trees or a neural network for a table | | | | |
| | **Total** | | | | **___ / 24** |

**What the total means** (the rule of the iteration page): 19 or more, ready for this part of a first round; 13 to 18, reread the pages of the questions that scored 0 or 1, then redo those questions the next day; 12 or less, reread the phase table of the iteration page and redo the whole round in three days.

## Part 2: "Why did you choose this model, and which alternatives did you try?"

Answer from the table you filled in [`../ablation-table.md`](../ablation-table.md) (your own project if you have one with real rows; otherwise the course project, said as a course project). About two minutes, timer on.

- **Seconds:** ___
- **Did I start with the baseline and the way I chose (the split, the score, the rule)?** _yes / no_
- **Did every row I mentioned have a number and say what it was compared with?** _yes / no_
- **Did I say what did not work, and the honest reason?** _yes / no_
- **Did I end with the decision and what would change it?** _yes / no_
- **Score (0–2):** ___ (2: all four, with numbers, in about two minutes; 1: one missing or far too long; 0: no table behind it, or a claim I cannot show)

## After the round

**The questions I scored 0 on, and the page that teaches each:**

_For example "7: said boosting can extrapolate with enough trees, 'Grow the tree, then stop it' and 'XGBoost, LightGBM and CatBoost'"._

**What went well:**

_One or two things to keep doing._

**The three weakest moments:**

1. _Where I went silent, rambled past a minute, or said something wrong, and why._
2. _..._
3. _..._

**Did a weak moment of the earlier rounds come back?** _yes / no, which one_

**What I will practice before the next round:**

_One concrete thing per weak moment. Redo the questions that scored 0 after one day, three days and a week._
