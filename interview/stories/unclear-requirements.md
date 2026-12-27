# Unclear requirements: what I did when a task could be read more than one way

Started in iteration 140, *Review: the data modeling round*. The question comes in several forms: "Tell me about a time when the requirements were unclear", "How did you handle an ambiguous problem?", "How did you narrow down a vague task?" The question banks estimate that 30 data engineering interviews out of 100 ask about unclear requirements, 50 AI engineering interviews out of 100 about handling an ambiguous problem, and about 25 machine learning engineering interviews out of 100 about narrowing down a vague task. The phase 'Stories and leadership' comes back to this story in 'From fog to plan'.

**Words used below.** **Requirements** are what the people who asked for a piece of work need from it. **Ambiguity** means a request can be read in more than one way, and the readings give different results. A **stakeholder** is a person who needs the work or is affected by it: the person who asked, the people who will use the result. **STAR** is the shape of the answer: Situation, Task, Action, Result.

What the interviewer listens for:

- **That you noticed the ambiguity early and named it**, instead of building the first reading that came to mind and finding out at the end.
- **How you made it concrete.** Whom you asked and what. Better than "what do you mean?": you restated the request with an example, offered two or three defined readings, and let the person choose.
- **That you decided, and wrote it down with the person who owned the need**: what was in, what was out, which definition, and why.
- **That you checked early**: a first small version, what the person said, what changed.
- **The result with a number**, and what you learned.

- **Length:** about two minutes out loud, about 250 to 300 words.
- **Shape:** STAR, with the Action told as four moves: noticed and named it, made it concrete, decided and wrote it down, checked early.
- **Honest:** only what really happened. A story from a real job, study or project is the strongest. If you have none that fits, the course project can show the method (part "An example you can tell" below), but it is a project of your own, built to learn, with made-up colleagues, and you must say so. Never put the course project into a story as if it were a job.
- **"I", not "we".** Say what you asked, decided and built, and what others did because of it.
- **Kind about the person who asked.** A vague request is normal; people describe needs, not tables. A story that blames them loses the interviewer, who imagines being that person.

---

## Your situation

_Think of a real moment when a task was unclear at the start. Prompts:_

- _What exactly was asked, in the words of the person who asked? (A report, a metric, a "dashboard of ...", a model that "makes X better", a migration "like the old one".)_
- _How many readings did it have? Write two of them, and what each would have produced (other data, other numbers, other work)._
- _When did you notice: before starting, halfway, or when someone saw the result? How?_
- _Who owned the need, and who else cared about the answer?_
- _What would have happened if you had built the wrong reading: how much work lost, which wrong number in front of whom?_

---

## The story (STAR)

### Situation

_One or two sentences: the project, who asked for what, in their words. One number (the size of the work, the people who would use it, the deadline)._

### Task

_One sentence, with "I": what you were responsible for delivering._

### Action: four moves

_The longest part, about three fifths of the time. One or two sentences for each move, each with a reason:_

- _**Noticed and named it.** What told you the request could be read more than one way (the data, two people who used the same word differently, a number that came out twice)? Whom did you tell?_
- _**Made it concrete.** Did you ask what decision the result would serve? Did you restate the request with an example? Which two or three readings did you offer, each defined (what is counted, the rule, the time window, what is left out)?_
- _**Decided and wrote it down.** Which reading was chosen, by whom, and why? What was left out on purpose? Where was it written? If you kept two readings, why was that cheap?_
- _**Checked early.** What small first version did you show, how soon, and what changed after the person saw it?_

### Result

_What was delivered, as numbers (time saved, people who used it, a wrong number that never reached a meeting). What happened later. Then one sentence: what you learned, or what you would do sooner next time (look at the data first, offer readings instead of asking open questions, show something in two days)._

Time out loud (aim for about 2 minutes): ___ seconds

---

## For "an ambiguous problem" and "how did you narrow it down?"

_The same story, with the Action stressed as narrowing. AI and machine learning interviewers ask it this way. Prompts:_

- _**From a goal to a decision:** who would act on the answer, and what would they do differently?_
- _**From a decision to a target you could measure:** the one number that would say "it works", with its definition, and how you would measure it (for a model or an assistant: on how many labeled examples, judged how)._
- _**What you left out on purpose**, and why that was safe._
- _**The first version:** what it was, how soon, what it showed._

---

## An example you can tell: "revenue per customer state" in Orbit's data model

_This is the course project, phase 12 of Orbit. It is a project of your own, built to learn, on your own server, with real public data (the Olist shop's orders) and invented colleagues. If you tell it, say so in the first sentence ("In a project of my own, a data model of an online shop ..."), and use it to show the method, not as a job story. The numbers are real measurements of that project._

- _**Situation:** the first report asked of the new analytical model was "revenue per customer state" (Priya's request in 'A star schema for the shop'). Olist writes an address on every order, and one person's orders can carry different addresses._
- _**Noticed and named it:** before building the report, the data showed that 39 people had ordered from more than one state. So "revenue per state" could mean the state written on each order, or where the person lives now. Measured, the two readings differed in 18 states, by 3,450.96 reais in all ('History: slowly changing dimensions')._
- _**Made it concrete:** instead of an open question, the two readings side by side, with one person's three orders as the example: São Paulo in May, Santa Catarina in September, Ceará in November. By the first reading each order stays in its own state; by the second all three count for Ceará._
- _**Decided:** both readings answer real questions ("where did the money come from?" and "what do our customers, as they are today, buy?"), and keeping both was cheap. So the model keeps every version of a customer with the moments it was valid, and each order item stores two keys: the version valid at the order and the person ('The right version at the right time'). The report prints both readings side by side._
- _**Checked:** a check in the build compares the state of every one of the 112,650 items with the state written on its own order: 0 differences. And a trap found on the way: writing the date range with `BETWEEN` (both ends included) counted 324 items twice, so the model uses half-open ranges._
- _**Result:** both reports come from the same tables, both totals are 13,591,643.70 reais to the cent, and "which state?" has a written answer instead of two silent ones._
- _**What it taught you:** write it yourself. Ideas: look at the data for the ambiguity before building; offer readings with an example instead of asking "what do you mean?"; when keeping both readings is cheap, keep both._

---

## Checklist

- [ ] The request in the words of the person who asked.
- [ ] The two readings, and what each would have produced.
- [ ] When and how I noticed, and whom I told.
- [ ] What I asked, restated or offered to make it concrete.
- [ ] The decision, who made it with me, and where it was written.
- [ ] The first small version and what changed after it.
- [ ] A number in the result; one sentence of what I learned.
- [ ] "I" for what I did; kind about the person who asked; nothing that did not happen; the course project called my own project if I use it.
- [ ] About two minutes out loud.

**Questions this story can answer:** _list two or three, for example "Tell me about a time the requirements were unclear", "How do you handle ambiguity?", "How did you narrow down a vague problem?", "Tell me about a time you had to make a decision with incomplete information"._

---

## Old versions

_Paste each old version here with its date when you rewrite it._
