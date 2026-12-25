# Dig deep: finding the root cause

Started in iteration 048, *Review: the SQL round*. The question sounds like "Tell me about a time you had to dig deep to find the root cause of a problem." The question banks estimate that 20 data engineering interviews out of 100 ask it. Amazon names the habit in one of its leadership principles, *Dive Deep*: leaders "stay connected to the details, audit frequently, and are skeptical when metrics and anecdote differ."

The same story, told from another side, answers a second question: "Tell me about a decision you made with incomplete information" (20 data engineering, 30 AI engineering and 15 machine learning engineering interviews out of 100, by the banks' estimates). So this file has one story and two endings.

- **Length:** under two minutes out loud, about 250 to 300 words. The interviewer will ask for the details they want.
- **Shape:** STAR (Situation, Task, Action, Result), with the Action told as an investigation: the symptom, the guesses, the checks that ruled guesses out, the cause, the fix, and what stops it from happening again.
- **Honest:** only what really happened. Orbit is a project you built yourself, to learn, on a real server with real data. Say so ("in a project of my own, I ..."). If you use the made-up case of the lab, say that the causes were planted on purpose to practise the method; the drill-down of May 2018 is real data and needs no such warning.
- **"I", not "we".** Say what you decided, and why.

---

## Facts you can use from this course

Every number below was measured in 'Why did the number drop?' (iteration 047) on this server. Pick one of the two stories, or tell A and mention B as a second proof.

**A. The 06:00 report that was 10% down** (a made-up case built from real sales; the two causes were planted on purpose):

- The report: revenue of Tuesday 3 April 2018 was 32,792.31 reais at 06:00, −10.0% against the average of the four Tuesdays before (36,432.57).
- First check, is it unusual: from March 2017 to July 2018, 143 of 518 days (27.6%) were at least 10% below their usual day. One such day alone is ordinary.
- Second check, the data: 265 item rows against 303 on a usual Tuesday; no duplicates; the batch of the state RS (Rio Grande do Sul) arrived at 09:12, after the 06:00 report; RS sold on all four usual Tuesdays and had nothing in the report.
- After the late batch: 35,604.51, −2.3%. The RS "drop" was all data: RS really sold 2,812.20, more than its usual 2,191.69.
- What was left: one seller at 0.00 against a usual 1,181.62 (−3.24 points); a second source, the sellers' admin log, said "listings paused at 22:47 on 2 April". A real change.
- The split of the 3,640.26 drop: 2,812.20 (−7.72 points) data problem, gone by 09:12; 642.00 (−1.76 points) real change; 186.06 (−0.51 points) ordinary noise.
- The trap avoided: the biggest segment in the report (RS, −6.02 points) was not the cause of anything real, and the first cause found (the late batch) hid a smaller real one.
- What was left behind: `drill.py`, a script that runs the same checks and the split on any day.

**B. The real drop of 21 to 31 May 2018** (real Olist data):

- Every day from 21 to 31 May 2018 was 31.2% to 59.0% below its usual day; Wednesday 23 May: 17,501.05 against 44,856.40, −61.0%, 132 orders against 284 to 357.
- The data could not be checked for late loads: the public data has no load times. Said so, instead of pretending.
- The drill-down: every block of four hours fell (31% to 94%), 24 of 25 states fell, 17 of 19 big categories fell; the five sellers that lost most explained only 10.91 of the 60.98 points.
- The conclusion: a cause that touched the whole shop at once, not one seller, state or hour. The data says where and when, not why; the why came from outside: Brazil's truck drivers' strike, from 21 May to about 1 June 2018. It fits the timing and the pattern: São Paulo, where about 60% of the sellers are, fell least (−47%).

---

## The story (STAR)

### Situation

_One or two sentences: which number looked wrong, who noticed, and why it mattered (a decision, a meeting, money). For A: a report 10% down, a chief executive who wanted the reason before a call._

### Task

_One sentence, with "I": what you had to find out, and by when._

### Action: the investigation

_The longest part, about three fifths of the time. Three or four decisions, each with its reason. Prompts:_

- _**The first question you asked.** Was the change unusual at all? Against what did you compare it, and why that comparison (the same weekday of earlier weeks)?_
- _**The guesses you had, and how you ruled them out.** Name at least one guess that turned out wrong: it shows you checked instead of believing._
- _**Why you checked the data first.** Which checks (row counts, load times, duplicates, segments at exactly zero), and what they found._
- _**How you split the number.** By which dimensions, and why points that add up to the whole, not percents._
- _**What made a lead into an answer.** Something noise cannot do: an exact zero, a mechanism, a second source._

### Result

_Before and after, as numbers: how much of the change was a data problem, how much a real change, how much noise. What was fixed, and what now stops it from happening again (a check that runs before the report, a script anyone can rerun). Then one sentence: what you learned, or what you would do differently._

Time out loud (aim for under 2 minutes): ___ seconds

---

## Second ending: the decision with incomplete information

_The same investigation, told as a decision. Prompts:_

- _**What you knew, and what you did not**, at the moment you had to decide (at 06:30, the RS batch had not arrived; the public data has no load times at all)._
- _**What waiting would cost, and what being wrong would cost.** Which mistake was cheaper to undo?_
- _**What you decided, and how you said it**: with your confidence, and with what would change your mind ("most of the drop looks like a late load; I will confirm when the batch arrives; one seller looks like a real change, confirmed by his admin log")._
- _**How you reduced the uncertainty afterwards**, and what happened when the missing facts arrived._

Time out loud: ___ seconds

---

## Checklist

- [ ] The symptom, the cause and the fix are three different sentences.
- [ ] At least one guess that I ruled out, and how.
- [ ] The data was checked before it was believed.
- [ ] A number in the result, before and after.
- [ ] What stops it from happening again.
- [ ] "I" for what I decided; nothing that did not happen; Orbit called my own project.
- [ ] Under two minutes out loud.

**Questions this story can answer:** _list two or three, for example "Tell me about a time you dug deep into a problem", "Tell me about a decision with incomplete data", "Tell me about a time the data was wrong"._

---

## Old versions

_Paste each old version here with its date when you rewrite it._
