# Incidents and postmortems

An **incident** is anything that hurts the people who use Orbit's data or products and needs someone to act: a report with wrong numbers, a table that is late, an assistant that gives wrong answers. A **postmortem** is the written record of one incident, made after it is over: what happened, what it hurt, what was done, why it happened, and what will change so that it does not happen again. Google's SRE book defines it as "a written record of an incident, its impact, the actions taken to mitigate or resolve it", with its causes and follow-up actions ([*Postmortem Culture*](https://sre.google/sre-book/postmortem-culture/)).

Orbit's postmortems are **blameless**: they look for the causes in the system (a missing test, a missing step, a tool that allowed the mistake) and never name a person as the cause. The same book says a postmortem "must focus on identifying the contributing causes of the incident without indicting any individual or team". People write honest postmortems only when they are not punished for them, and a system that lets one person's slip reach production will let the next person's slip through too.

**When to write one.** Every time data that someone read was wrong, every rollback of a release, every time an alert did not fire and a person found the problem first, and every drill. Write it within two working days, while people remember.

**Where.** One file per incident in this folder, named `YYYY-MM-DD-short-name.md`, from the template below. Written so far:

- [2026-12-30 · Drill: the revenue reports showed 1.8 times the revenue](2026-12-30-drill-revenue-reports-doubled.md) ('A bad deploy: undo wrong data')

## The template

Copy everything below the line into a new file and fill each part. Times are on one clock (say which); numbers come from queries, with the query.

---

```markdown
# YYYY-MM-DD · Short name of what readers saw

**Status:** draft / reviewed. **Severity:** 1 (money or customers hurt, many readers) / 2 (wrong data seen, few readers) / 3 (caught before readers). **Author:** ... **Reviewed by:** ...

## Summary

Two or three sentences: what was wrong, who saw it, for how long, how it was fixed.

## Impact

- Which tables, reports, dashboards and models had wrong data (the blast radius), and from when to when.
- Who read them in that time, and what they may have decided from them.
- What it cost (money, a decision, trust), if known.

## Timeline

| Time | What happened |
|---|---|
| | the change was merged / released / built |
| | the first sign (an alert, a person) |
| | someone started to respond |
| | the cause was found |
| | the wrong data was out of readers' sight (rollback, roll forward) |
| | the data was verified correct |

Time to detect = first sign − release. Time to recover = verified − first sign.

## Root cause and contributing causes

What in the system let this happen. Ask "why?" until the answer is something you can change. Several causes are normal; list them all. No names.

## What went well

## What went badly

## Where we were lucky

## Action items

| Action | Kind (prevent / detect / recover) | Owner | Status |
|---|---|---|---|

## Lessons
```
