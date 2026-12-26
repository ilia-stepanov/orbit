# Raising the bar: a time I raised the standards of my team

Started in iteration 068, *Review: evaluation*. The question sounds like "Tell me about a time you raised the standards of your team", or "Tell me about a time you got a team to adopt a new practice", or "How do you use reviews to keep the quality of your team's work up?". The question banks estimate that 30 AI engineering interviews out of 100 ask about getting a team to adopt evals or another new practice, 25 about raising the bar with standards and design reviews, and 15 data engineering interviews out of 100 each about raising standards and about reviews and standards. Amazon names the habit in one of its leadership principles, *Insist on the Highest Standards*.

What the interviewer listens for: that you noticed a gap others lived with, that you made the better way **easy** and **automatic** instead of asking people to try harder, that others really adopted it (not only you), and that you can show the difference with a number.

- **Length:** about two minutes out loud, about 250 to 300 words. The interviewer will ask for the details they want.
- **Shape:** STAR (Situation, Task, Action, Result), with the Action told as four moves: show the problem with evidence, make the standard concrete and written, make it cheap and automatic, bring people along.
- **Honest:** only what really happened. A story from a real team is the strongest. If you have none that fits, the Orbit project of this course can show the method (part "An example you can tell" below), but it is a project of your own, built to learn: there was no team, and you must say so. Never put the course project into a story as if it were a job.
- **"I", not "we".** Say what you decided and did, and what others did because of it.

---

## Your situation

_Think of a real moment in a team you worked in, at work, at university or in an open-source project, when the quality of something was left to luck or to memory. Prompts:_

- _What was done by hand, or not at all, that should have been checked every time? (Changes tested on "the cases I remember", reviews that only checked style, numbers reported without how they were made, a release with no checklist.)_
- _What did it cost, or almost cost? One concrete event is better than a general feeling: a bug that reached users, a wrong number in a meeting, a change that had to be rolled back._
- _Why had nobody fixed it? (No time, nobody owned it, it seemed fine, the right way was slow.)_

---

## The story (STAR)

### Situation

_One or two sentences: the team, the gap, and the event that made it visible. One number if you have one._

### Task

_One sentence, with "I": what you set out to change. Did someone ask you, or did you take it on yourself? (Taking it on yourself is a strength here: say it.)_

### Action: four moves

_The longest part, about three fifths of the time. One or two sentences for each move, each with a reason:_

- _**Showed the problem with evidence, before proposing a rule.** What did you measure or collect, and how did you show it to the team? (People adopt a standard when they see the failure it prevents, not when they are told.)_
- _**Made the standard concrete and written.** What exactly became the rule: a checklist, a test set, a threshold, a template for design documents? Where is it written, and does each rule say why?_
- _**Made it cheap and automatic.** How long did the check take, and what did you do to make it fast (reuse, a quick mode)? Where does it run by itself (a hook, CI, a review bot)? A standard that costs ten minutes by hand gets skipped._
- _**Brought people along.** Who did you convince first, and how? Did you change the standard after someone's objection? How did you handle a person who disagreed? Who owns it now?_

### Result

_Before and after, as numbers: how many changes now pass the check, a failure it caught that would have shipped, time saved, fewer incidents or rollbacks. That others use it without you. Then one sentence: what you learned, or what you would do differently._

Time out loud (aim for about 2 minutes): ___ seconds

---

## An example you can tell: the exam and the gate of the handbook assistant

_This is the course project, phase 06 of Orbit. It is a project of your own, built to learn, on your own server, with an invented handbook and invented colleagues. If you tell it, say so in the first sentence ("In a project of my own ..."), and tell it as the standard you set for your own work, not for a team. The numbers are real measurements of that project. Use it to practise the four moves, or as a second example after a real one._

- _**Situation:** the assistant answered 30 of 30 easy test questions; reading fifty mixed answers one by one found 12 bad answers in six kinds of failure, none among the 24 easy questions ('Look at the answers first'). Changes to the prompt were tested by running a few commands by hand, on whatever cases came to mind (the ticket of 'The eval harness and the gate')._
- _**Showed the problem:** the reading and its six groups, and a rough automatic check that agreed with reading on 48 of 50 answers yet passed two bad ones ('Look at the answers first')._
- _**Made it concrete:** a golden set of 50 checked cases with evidence, kinds and a held-out part ('Build a golden set'); scores for the search and the answer apart ('Search scores', 'Answer scores'); a grader whose agreement with careful marks was measured before it was trusted (the marks are the course author's, an AI model's, until you add your own with `judge.py mark`): correctness TPR 0.826, κ 0.757; faithfulness TPR 0.30, so faithfulness only warns ('A model as the grader', 'Can we trust the grader?'); 14 written rules, each with a `why` ('The eval harness and the gate')._
- _**Made it cheap and automatic:** one command; a cache of replies, so a rerun with nothing changed took 19 s instead of 561 s, and a quick run of the dev part 175 s; a script whose exit status a pre-push hook can use to stop a push ('The eval harness and the gate')._
- _**Result:** the gate turned away a prompt that looked better on the overall numbers (behaviour 38 to 40 of 50) but answered unanswerable questions (4 of 8 declined fell to 1 of 8) and invented two new citations; it also turned away the prompt with the most right answers (32 against 29), because it stopped declining. And honest ranges: a gain of 3 cases in 50 had a paired range of −0.06 to +0.18, so "accepted" was never sold as "better" ('The eval harness and the gate', 'Is the difference real?')._
- _**What it taught you:** write it yourself. Ideas: read before measuring; a standard nobody runs is no standard; counts that must be zero do not belong in an average._

---

## For "How do you use reviews to keep standards?"

_The same story, told from the side of reviews. Prompts:_

- _**What a review checks, written down:** a checklist or a template (for a design: requirements, the numbers that decide, risks, how it will be measured; for code: tests, the version of every result, no number without its command)._
- _**What machines check, so people do not have to:** formatting, tests, the exam, the gate. Reviewers then spend their time on decisions, not on spaces._
- _**How you give a review:** questions instead of orders, a reason for every request, separate "must fix" from "suggestion", and the same rules for your own work._
- _**How the standard rises over time:** every incident adds a check or a case; limits only tighten without a written reason (a ratchet)._

---

## Checklist

- [ ] A concrete gap and the event that made it visible.
- [ ] The standard shown with evidence before it was proposed.
- [ ] The standard written, with a reason for each rule.
- [ ] Made cheap and automatic, with how long it takes.
- [ ] Others adopted it; how I handled someone who disagreed.
- [ ] A number in the result, before and after.
- [ ] "I" for what I did; nothing that did not happen; the course project called my own project if I use it.
- [ ] About two minutes out loud.

**Questions this story can answer:** _list two or three, for example "Tell me about a time you raised the bar", "How did you get a team to adopt evals?", "How do you run design reviews?", "Tell me about a time you improved a process"._

---

## Old versions

_Paste each old version here with its date when you rewrite it._
