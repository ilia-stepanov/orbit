# Mock round 6: ten minutes of data modeling

From iteration 140, *Review: the data modeling round*. One business you have never modeled, a network of parcel lockers, designed in ten minutes and said out loud, as if an interviewer were listening. The layout follows [template.md](template.md), with one block per stretch of minutes instead of one per question, because a modeling round is one long answer. Your earlier rounds are in [019-sql-basics.md](019-sql-basics.md), [048-sql-round.md](048-sql-round.md), [058-ml-coding-round.md](058-ml-coding-round.md), [080-linear-models-round.md](080-linear-models-round.md) and [105-metrics-round.md](105-metrics-round.md): read their weakest moments before you start.

**Words used below.** The **grain** of a table is what one of its rows stands for, said as "one row per ...". A **fact table** holds one row per event or measurement, with numbers to add up; a **dimension table** describes the who, what, where and when. **Cardinality** says how many rows on one side of a link go with one row on the other (one-to-one, one-to-many, many-to-many). An **assumption** is a guess said out loud, with its reason and what would change if it is wrong.

**The rules of the round:**

- Start a timer for 10 minutes. Paper and a pen are your whiteboard.
- Talk the whole time. Say each decision with its reason ("one row per parcel, because two of the three questions are about the parcel's journey"). When you are stuck, say where you are stuck and how you would decide.
- In the first thirty seconds, write your clarifying questions below, then read the interviewer's answers at the start of *Answers: practice* on the iteration page: **only** the answers to the questions you asked. For anything else, say your own assumption and write it down, marked *assumed*.
- At minute 8, read the interviewer's twist (the last point of the interviewer's answers) and answer it.
- Do not open the model answer until the 10 minutes are over.

## The round

- **Date:**
- **Kind of round:** data modeling, one unfamiliar business, 10 minutes, out loud
- **Recorded?** _yes / no. A voice recording on your phone shows every long silence._

## The task

> "We run a network of parcel lockers: metal cabinets in supermarkets and stations, each with compartments of a few sizes. Online shops send parcels to them, a courier puts each parcel into a free compartment, and the recipient gets a code to open it. Design the data model for our reporting. You have ten minutes."

### 0:00 to 0:30: questions and assumptions

- **Time used:** ___ seconds
- **The questions I asked** (two to four, each one whose answer changes the model): _..._
- **The answers I got:** _..._
- **My assumptions, said out loud** (what, why, what changes if wrong): _..._

### 0:30 to 2:00: processes, grain, tables, the tricky point

- **Business processes, as verbs, and the one I started with:** _..._
- **Each fact table and its grain, "one row per ...":**
  - _..._
- **The main tables around them:** _..._
- **The tricky point I named, and how the model handles it:** _..._

### 2:00 to 4:00: the drawing

- **Boxes and links** (five to eight boxes, cardinality on every link): _copy or photograph the drawing here_
- **The link I read out loud:** _..._

### 4:00 to 6:00: keys and history

- **Business keys and surrogate keys:** _..._
- **What happens to a row that points to something unknown, or not happened yet:** _..._
- **What changes over time, and how each is kept** (overwrite, a new version with valid-from and valid-to, or copied into the fact at the moment): _..._

### 6:00 to 8:00: the model tested with the three questions

1. _Which fact, which dimensions, which filter:_ _..._
2. _..._
3. _..._

- **Anything the model could not answer, and what I added:** _..._

### 8:00 to 10:00: the twist

- **The twist:** _..._
- **What I said changes, and what stays:** _..._

## Scoring sheet

Score each point when the timer has rung, against the model answer in *Answers: practice* on the iteration page: **2** if done fully and said out loud with a reason, **1** if partly done or only after a long silence, **0** if missing. A different design scores full points when it has its reasons and answers the three questions.

| # | Point | Score (0–2) |
|---|---|---|
| 1 | Asked two to four questions that change the model, and said at least one assumption with its reason, in about thirty seconds | |
| 2 | Named the business processes as verbs, and said which one I started with and why | |
| 3 | Gave the grain of every fact table as a sentence "one row per ..." | |
| 4 | Drew five to eight boxes with the cardinality on every link, and read one link out loud | |
| 5 | Named the tricky point before the interviewer did (a full locker leaves no row; how full a locker is, is a level) | |
| 6 | Chose the kind of each fact table for a reason (a process with steps, a level per day, single events), and said that a level is never added up over days | |
| 7 | Keys: business key against surrogate key, an unknown row instead of an empty key, no phone numbers in the reporting tables | |
| 8 | History: which attributes change and how each is kept; prices and deadlines of the moment copied into the facts | |
| 9 | Tested the model with the three questions: ratios from counts, the window that has not closed yet, money at its own grain | |
| 10 | Took the twist calmly, said what changes and what stays, and talked the whole ten minutes | |
| | **Total** | **___ / 20** |

**What the total means** (the rule of the iteration page): 16 or more, ready for this part of the round; 11 to 15, redo the weak parts after one day, then the whole round after three days with a spare business (below); 10 or less, reread *Drill: model five businesses* and theory part 2 of the iteration page, and redo the round in three days.

## After the round

**Compared with the model answer:** _which fact table did I miss, which grain did I say as a noun instead of a sentence, which rule of the moment did I forget to copy into the facts?_

**What went well:**

_One or two things to keep doing._

**The three weakest moments, and the page that teaches each:**

1. _Where I went silent, got lost, or said something wrong, and why. For example "a long silence before the grain: 'Grain, facts and dimensions'"._
2. _..._
3. _..._

**Did a weak moment of the earlier rounds come back?** _yes / no, which one (for example "I gave no number", from round 5)_

**What I will practice before the next round:**

_One concrete thing per weak moment, for example "say the grain of every fact table before drawing a box"._

## Spare businesses for the next rounds

No model answers for these: score them with the same sheet and the checklist of theory part 2 of the iteration page. Pick one you have not done, set the timer, and ask your clarifying questions out loud; answer them yourself as a sensible interviewer would, and write the answers down before you start.

- **A public library:** titles and their physical copies, loans and renewals, hold requests that wait for a copy, branches that send copies to each other.
- **A gym chain:** members and their plans, visits through the door, class bookings and no-shows, a membership frozen for a month.
- **An airline loyalty program:** miles earned on flights and at partners, miles spent, tiers that depend on the past year, miles that expire.
