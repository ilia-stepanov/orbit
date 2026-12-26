# Mock round 5: rapid questions on metrics

From iteration 105, *Review: measuring models*. Twenty short questions in twelve minutes, said out loud, the way an interviewer checks that you can measure a model before going deeper. The layout follows [template.md](template.md), with one row per question instead of one block, because a rapid round has many short answers. Your earlier rounds are in [019-sql-basics.md](019-sql-basics.md), [048-sql-round.md](048-sql-round.md), [058-ml-coding-round.md](058-ml-coding-round.md) and [080-linear-models-round.md](080-linear-models-round.md): read their weakest moments before you start, above all those of 080, the first rapid round.

**The rules of the round:**

- Start a timer for 12 minutes. That is about 36 seconds per question. When a question takes longer, finish your sentence and move on.
- Read each question from the practice of the iteration page, answer out loud, then write two or three words in the table below (enough to remember what you said), and go to the next one. Do not look at the model answers until the timer rings.
- A good answer has up to four short beats: **the answer** in one sentence, **why** in one sentence, **one number or formula** (from Orbit's runs if you can: the late-delivery exam of 18,603 orders with 672 late, the fraud exam of 59,942 payments with 77 frauds), and **one trap** or limit. Stop there: the interviewer will ask for more if they want it.
- If you do not know, say so in one sentence and say how you would find out ("I would check it on ten made-up orders"). Silence scores 0; an honest "I am not sure, here is how I would check" can score 1.
- Record yourself on your phone if you can: you will hear every long pause and every "um".

## The round

- **Date:**
- **Kind of round:** machine learning fundamentals, rapid questions on metrics, 20 questions in 12 minutes, out loud
- **Recorded?** _yes / no_

## Each question

Score each answer when the timer has rung, against the model answers in *Answers: practice* on the iteration page:

- **2 points:** you said every point under "Must say", with a correct number or formula, in about 36 seconds.
- **1 point:** the core idea was right, but a must-say point was missing, a number was wrong, or you went far over time.
- **0 points:** wrong, blank, or so long that the main point was lost.

| # | Question (short) | What I said (two or three words) | Seconds | Must-say points I missed | Score (0–2) |
|---|---|---|---|---|---|
| 1 | Confusion matrix, which way round | | | | |
| 2 | Precision and recall, when each | | | | |
| 3 | F1, why the harmonic mean | | | | |
| 4 | Why accuracy misleads | | | | |
| 5 | Choose the threshold | | | | |
| 6 | ROC-AUC in one sentence | | | | |
| 7 | ROC-AUC without a library | | | | |
| 8 | What ROC-AUC does not see | | | | |
| 9 | PR-AUC or ROC-AUC? | | | | |
| 10 | Average precision, area or not | | | | |
| 11 | 1% positives: what do you do | | | | |
| 12 | Weights and resampling: the probabilities | | | | |
| 13 | Calibration, how to measure | | | | |
| 14 | Fix a badly calibrated model | | | | |
| 15 | Train, validation, test | | | | |
| 16 | k-fold, and when random is wrong | | | | |
| 17 | Leakage, two examples | | | | |
| 18 | Detect leakage | | | | |
| 19 | High bias or high variance | | | | |
| 20 | How sure is the metric | | | | |
| | **Total** | | | | **___ / 40** |

**What the total means** (the rule of the iteration page): 32 or more, ready for this part of a first round; 22 to 31, reread the pages of the questions that scored 0 or 1, then redo those questions tomorrow; below 22, reread the phase table of the iteration page and redo the whole round in three days.

## After the round

**The questions I scored 0 on, and the page that teaches each:**

_For example "10: said average precision is the trapezoid area, 'ROC or precision-recall?', theory part 5"._

**What went well:**

_One or two things to keep doing._

**The three weakest moments:**

1. _Where I went silent, rambled past a minute, or said something wrong, and why._
2. _..._
3. _..._

**Did a weak moment of the earlier rounds come back?** _yes / no, which one (for example "I gave a definition but no number", from round 4)_

**What I will practice before the next round:**

_One concrete thing per weak moment, for example "say every answer in four beats, and stop". Redo the questions that scored 0 after one day, three days and a week._

## Look past the score: what the lab showed me

Fill this in after step 4 of the practice, from the output of `labs/105-review-measuring-models/look_past_the_score.py`. One line each, in your own words, with one number.

- **The slice where the model is weakest, and why I think so:** _..._
- **The slice where an interval was too wide to conclude anything:** _..._
- **What the worst false alarms have in common:** _..._
- **What the misses have in common, and one feature I would try:** _..._
- **What a bootstrap spread can and cannot tell me:** _..._
- **The one check I will add to my own "before I trust a model" list:** _..._
