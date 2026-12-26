# A tight deadline: what I did when not everything could be done in time

Started in iteration 093, *Review: a daily batch pipeline*. The question comes in several forms: "Tell me about a time you had a tight deadline", "How did you prioritize when you could not do everything?", "Tell me about a time you had to choose between quality and speed." The question banks estimate that 30 data engineering interviews out of 100 ask about a deadline and priorities, 40 AI engineering interviews out of 100 about a deadline that forced a choice between quality and speed, and 20 machine learning engineering interviews out of 100 about priorities under a hard deadline.

What the interviewer listens for:

- **That you saw the problem early** and said so, instead of hoping and then missing the date in silence.
- **How you chose.** Not "I worked harder", but a list of what had to be done, sorted by what it was worth and what it cost, and a line drawn: above it, what you did; below it, what you dropped or moved to later.
- **What you did not cut.** Speed is bought with scope (fewer features), never with correctness that nobody will notice until it hurts. Say what was not negotiable, and why.
- **That you told people.** Who needed to know about the cut, when you told them, and how they took it.
- **The result with a number**, and what happened afterwards to the part you dropped (the honest end of the story).

- **Length:** about two minutes out loud, about 250 to 300 words.
- **Shape:** STAR (Situation, Task, Action, Result), with the Action told as four moves: see it early, list and choose, protect what must not break, tell people.
- **Honest:** only what really happened. A story from a real job, study or project is the strongest. If you have none that fits, the course project can show the method (part "An example you can tell" below), but it is a project of your own, built to learn: there was no client and no real deadline, and you must say so. Never put the course project into a story as if it were a job.
- **"I", not "we".** Say what you decided and did, and what others did because of it.

---

## Your situation

_Think of a real moment when the time was shorter than the work. Prompts:_

- _What was the deadline, who set it, and why could it not move? (A release, a meeting with a client, a legal date, the start of a sales season, an exam.)_
- _When did you notice that not everything would fit? How much was missing: a day, a week, half of the work?_
- _What was on the list? Write every item, then mark each one: must have, should have, nice to have._
- _What would have happened if you had missed the date, and what if you had shipped something wrong?_

---

## The story (STAR)

### Situation

_One or two sentences: the project, the deadline and why it mattered. One number (the days left, the size of the work)._

### Task

_One sentence, with "I": what you were responsible for delivering, and by when._

### Action: four moves

_The longest part, about three fifths of the time. One or two sentences for each move, each with a reason:_

- _**Saw it early and said so.** When did you see that the work did not fit, how did you know (an estimate, a count of what was left), and whom did you tell first?_
- _**Listed and chose.** What was on the list, and by what did you sort it (value to the user, risk, cost)? Where did you draw the line? Did you agree it with the person who owned the deadline?_
- _**Protected what must not break.** What did you refuse to cut, and why: correctness of money, data that cannot be repaired later, a check that stops wrong numbers? What did you do to make it safe to drop the rest (a feature switched off, a manual step written down)?_
- _**Told people and kept them informed.** Who heard about the cut, and when? What did you promise for later, and did you keep it?_

### Result

_The date met or not, and what was delivered, as numbers. What happened later to the part you dropped. Then one sentence: what you learned, or what you would do differently (estimate earlier, cut earlier, ask for help sooner)._

Time out loud (aim for about 2 minutes): ___ seconds

---

## An example you can tell: Orbit's first nightly pipeline

_This is the course project, phase 08 of Orbit. It is a project of your own, built to learn, on your own server, with real public data (the Olist shop's orders, New York taxi rides) and invented colleagues. The "deadline" below is a made-up situation built on the real order of the work; if you tell it, say so in the first sentence ("In a project of my own, I set myself ..."), and use it to practise the four moves, not as a job story. The numbers are real measurements of that project._

- _**Situation:** the order system was to stop writing into the reports and leave one file a night instead (Maya's ticket of 'A small pipeline: read, check, write'); the reports had to keep working from the first night._
- _**Listed and chose:** the full list was long: an API client, files bigger than memory, Parquet, DuckDB reports, tests, safe re-runs, a schedule. For the first night only three things were needed: read the file, keep broken rows out with their reasons, write the good rows, and a log that says what happened. The first version did exactly that, and wrote CSV, kept the whole file in memory, and appended rows ('A small pipeline')._
- _**Protected what must not break:** money exact to the cent (Python's `Decimal`, not floats); every check before the first write, so a refused file writes nothing; a whole file refused when more than 10% of its rows break the rules. These were not cut, because a wrong revenue number is worse than a late one._
- _**What was knowingly left for later, and written down:** the first version stored every row twice when run twice (695 lines instead of 348). The page said so on the first day and named the fix; 'Idempotency: safe to run twice' then made a re-run change nothing (1 run and 11 runs, the same fingerprint)._
- _**Result:** a working pipeline on day one, 7.6 ms for 358 rows, 347 good and 11 rejected with their reasons; by the end of the phase a nightly job with Parquet, tests, safe re-runs and a schedule (one night 1.0 s)._
- _**What it taught you:** write it yourself. Ideas: cut scope, never checks; write down what you left out, with the risk it carries; the first version is a promise about what comes next._

---

## For "quality or speed?"

_The same story, told as a trade-off. Prompts:_

- _**What "quality" meant in your case**: correct numbers, tests, clean code, a feature complete, documentation. Which of these could wait, and which could not?_
- _**The cost of each choice**: what shipping late would cost, and what shipping something wrong would cost, and who would pay._
- _**How you made the fast path safe**: a switch to turn the new part off, a check that stops bad data, a manual step written down, a date for the clean-up._
- _**What you would do the same, and what differently.**_

---

## Checklist

- [ ] The deadline and why it could not move.
- [ ] The moment I saw it would not fit, and whom I told.
- [ ] The list, the order, and where I drew the line.
- [ ] What I refused to cut, and why.
- [ ] Who heard about the cut, and when.
- [ ] A number in the result; what happened later to what I dropped.
- [ ] "I" for what I did; nothing that did not happen; the course project called my own project if I use it.
- [ ] About two minutes out loud.

**Questions this story can answer:** _list two or three, for example "Tell me about a tight deadline", "How do you prioritize?", "Quality or speed: tell me about a trade-off", "Tell me about a time you had to cut scope"._

---

## Old versions

_Paste each old version here with its date when you rewrite it._
