# A production incident: what broke, what I did, and what changed

Started in iteration 178, *Review: orchestration*. The question comes in several forms: "Tell me about a production incident you handled", "Tell me about an outage you were part of", "Tell me about a production incident you owned", "Tell me about a failure in production", "What is the worst mistake you made, and what did you learn?". The question banks estimate that 50 data engineering interviews out of 100 ask about an incident in production, 40 AI engineering interviews out of 100 ask about "a production incident you owned", and 40 machine learning engineering interviews out of 100 ask about a failure or an incident in production. The phase 'Serving and safe releases' comes back to this story after its game day ('Game day: roll back' and 'Review: serving and releases'), with an incident you will have practiced there.

**Words used below.** An **incident** is anything that hurts the people who use a system or its data and needs someone to act: a report with wrong numbers, a table that is late, a service that is down, a model that predicts nonsense. **Production** is the version of a system that real people use. **Incident response** is what happens from the first sign to the moment things are right again: detect, triage (decide how bad it is and who must know), mitigate (stop the harm first), verify, and learn. The **root cause** is the cause that, once changed, stops this kind of incident from coming back; most incidents have several **contributing causes**. A **postmortem** is the written record of an incident after it is over, and a **blameless** postmortem looks for the causes in the system, never in a person ([docs/incidents/README.md](../../docs/incidents/README.md)). **STAR** is the shape of the answer: **S**ituation, **T**ask, **A**ction, **R**esult.

What the interviewer listens for:

- **Ownership.** You acted, or you made sure someone did. "I", not "we", for what you did; and if your own change caused it, you say so plainly in the first sentences.
- **Calm order under pressure.** You stopped the harm first and looked for the cause after. Google's SRE book puts the order in one line: "Stop the bleeding, restore service, and preserve the evidence for root-causing."
- **Communication.** Who you told, when, and what: the people who read the wrong data, your manager, the people who could help.
- **The cause, in the system.** Why it could happen at all, down to something that can be changed; not "a colleague made a mistake".
- **A change that lasts.** A test, an alert, a step in a runbook, a change to the release process: something that makes the next incident of this kind impossible, or caught sooner.
- **Numbers.** How long until it was noticed, how long until it was fixed, what it reached (rows, readers, money, customers).
- **What you learned**, in one sentence, and what you would do sooner next time.

- **Length:** about two minutes out loud, about 250 to 300 words. The interviewer will ask for the details they want.
- **Shape:** STAR, with the Action told in the order of the response: noticed, judged how bad, told people, stopped the harm, found the cause, fixed it for good.
- **Honest:** only what really happened. A story from a real job, study or project is the strongest. If you use the course project, say so in the first sentence ("in a project of my own, ..."), and call the course's incident what it is: a drill, a mistake released on purpose to practice the response (see the example below).
- **Blameless, and still honest about yourself.** Blameless means you do not name a colleague as the cause. It does not mean hiding your own part: "my change had no test of its totals" is stronger than a story where nobody did anything.
- **Not a disaster story.** Choose an incident you can tell with a clear result, not one that is still open or that ended with someone fired.

---

## Your situation

_Think of a real incident: something in production that broke, was wrong or was late, that you noticed, answered, fixed or helped fix. Prompts:_

- _What did people see? A wrong number on a dashboard, a missing report, an error page, a model's strange answers, a bill that jumped._
- _How did it start, and how was it noticed: an alert, a test, a colleague, a customer? How long after it started?_
- _What was your role: on call, the author of the change, the person who noticed, the one who fixed it, the one who wrote the postmortem?_
- _How bad was it: who read or used the wrong thing, for how long, and what could they have decided from it?_
- _What did you do first, and why that first?_
- _What was the cause, and why could it happen at all?_
- _What changed afterwards, so that it does not happen again? Did you write a postmortem?_
- _If it was your own mistake, what exactly was it? Say it in one sentence._

---

## The story (STAR)

### Situation

_One or two sentences: the system, what went wrong as people saw it, and one number (how many readers, rows, customers, hours). For example "a revenue report the finance team uses for the board pack showed 1.8 times the real revenue"._

### Task

_One sentence, with "I": your role, and what you were responsible for at that moment (on call, the author of the change, the owner of the table)._

### Action: the response, in order

_The longest part, about three fifths of the time. One or two sentences for each step, each with its reason:_

- _**Noticed and judged.** How the first sign came; how you checked that it was real; how bad you judged it (who reads it, what they decide from it)._
- _**Told people.** Whom you told first and why (the readers before they find out themselves, your manager, someone who could help); how you kept them informed._
- _**Stopped the harm.** What took the wrong data or the broken service out of people's way first (a rollback, a switch back, a paused pipeline, a banner), before you knew the full cause. How long it took._
- _**Found the cause.** How you went from the symptom to the cause: what you compared, which guess turned out wrong, what proved it. Ask "why?" until the answer is something the system can change._
- _**Fixed it for good, and verified.** The real fix, the check that it was right (a test, a comparison, a number), and what you did about the data people had already read._

### Result

_Numbers: time to detect (from the start to the first sign), time to recover (from the first sign to correct data), what it reached. What changed afterwards (a test, an alert, a runbook step, a rule in reviews). Then one sentence: what you learned, or what you would do sooner next time._

Time out loud (aim for about 2 minutes): ___ seconds

---

## For "a failure" or "your worst mistake" (machine learning engineering interviews often ask it this way)

_The same story, when the incident was your own mistake, or a failure that never became an outage (a model that shipped and did worse, a migration that had to be undone). Prompts:_

- _**The mistake in one sentence**, early, with "I": what you did or did not do._
- _**What you did the moment you knew:** told people, undid it, measured the damage._
- _**Why it was possible:** what in the process let one person's slip reach production (no test, no review step, no staging)._
- _**What you changed** so that the next person cannot make the same mistake, and how you know it works._
- _**What you would do differently**, and what you now do every time because of it._

## For "an incident you were on call for" (AI and platform interviews)

_Prompts:_

- _**The alert:** what it said, at what time, and whether it was the right alert (or whether a person found the problem first, which is a finding about the alerting)._
- _**The runbook:** did one exist, did it help, and what did you add to it afterwards?_
- _**Who else:** whom you woke, and why them; who led the response, who changed the system, who kept the readers informed._

---

## A worked example from the course drill: "the revenue reports showed 1.8 times the revenue"

_**This was a drill, not a real incident.** In 'A bad deploy: undo wrong data' the course released a mistake on purpose, in a copy of the shop's database, to practice the response; nobody read the wrong numbers and nobody decided anything from them. Sam and Priya are made-up colleagues of the made-up company Orbit. Every number is a real measurement of that drill ([the postmortem](../../docs/incidents/2026-12-30-drill-revenue-reports-doubled.md)). Do not tell it as an incident you lived. If you use it in an interview, say that it is a drill you ran in a project of your own, and tell only what you did and measured._

- **Situation:** in a project of my own, a warehouse built by dbt (the tool that builds tables from SQL files) on PostgreSQL, I ran a drill: a release added two revenue reports, one for a board pack (Sam, finance) and one for a sellers' dashboard (Priya, the shop). Both showed 24,475,345.97 reais of revenue instead of 13,591,643.70, 1.80 times too much, and every automatic check passed.
- **Task:** I was the engineer on call for the warehouse, and in the drill the author of the release. My job was to take the wrong numbers out of sight, find why the checks let them through, and make sure it could not pass again.
- **Noticed and judged:** I compared the reports' total with the fact table's, which a test ties to the shop's own tables on every build: 1.801 times. The reports' order count was exactly right (98,666), which is what made the wrong revenue believable. Severity 2: wrong data in production, few readers.
- **Told people:** the release declared its readers as dbt exposures, so the manifest (dbt's file that describes every model, test and arrow) gave the blast radius at once: 2 models, 4 tests and 2 exposures, with their owners. Those two owners were the people to tell first.
- **Stopped the harm:** I rolled back to the previous release that had passed CI: switching the release link took 0.03 s, rebuilding production 11.6 s. The two report tables were still there, still wrong: dbt never drops a table whose model is gone. I listed the orphans against the release's manifest and dropped them. Wrong data out of sight 11.8 s after it appeared; recovery by the machine 12.21 s (median of three runs).
- **Found the cause, asking why:** why 1.8 times? The report's base joined the order profiles on two of the three columns of their key, so credit card orders matched two profiles and their items appeared twice. Why was that possible? The report rebuilt a link the fact table already had (each item with its profile's surrogate key, reconciled every night). Why did CI pass? The new models had tests of their shape (a unique key per row, revenue not empty), and grouping hides a fan-out from key tests; the reconciliation of the star does not read the reports. Why no test of the money? Nothing required one for a model that reports money.
- **Fixed for good:** the report now starts from the fact table and joins dimensions by their surrogate keys, and a new test ties each report's total to the fact table. On the broken code that test failed in CI; on the fix it passed, and both reports said 13,591,643.70.
- **Result:** time to recover 12.2 s of machine time; time to detect would have been the real problem, because nothing automatic looked at the reports' money. Five action items in a blameless postmortem: money models get a reconciliation test (done), report models join by surrogate keys (review rule), every dashboard declared as an exposure, orphans dropped after every rollback (added to the runbook), and write-audit-publish for production builds (measured in the lab: a rollback by schema swap in 3.5 ms against an 11.39 s rebuild; still open). What I learned: green checks mean that the checks someone wrote passed, and a rollback of code is not a rollback of data.

---

## Checklist

- [ ] A real incident, with a clear result; if it is the course drill, called a drill in the first sentence.
- [ ] My role in one sentence; my own mistake said plainly, if it was mine.
- [ ] The harm stopped before the cause was hunted, with the time it took.
- [ ] Who I told, and when.
- [ ] The cause found by asking "why?" until it was something the system could change; no person named as the cause.
- [ ] The fix, how it was verified, and what changed so that it cannot happen again.
- [ ] Numbers: time to detect, time to recover, what it reached.
- [ ] One sentence of what I learned; "I" for what I did; about two minutes out loud.

**Questions this story can answer:** _list two or three, for example "Tell me about a production incident you handled", "Tell me about a failure", "Tell me about a time you made a mistake", "Tell me about a time you were under pressure", "Tell me about a time you dug deep to find the cause of a problem" (see also [dig-deep-root-cause.md](dig-deep-root-cause.md))._

---

## Old versions

_Paste each old version here with its date when you rewrite it._
