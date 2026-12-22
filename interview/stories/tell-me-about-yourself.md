# Tell me about yourself

Started in iteration 009, *Review: talking to a model*. This is the first question of almost every interview: the question banks estimate that 95 AI interviews out of 100, and 90 data engineering interviews out of 100, start with it. Your answer is an **elevator pitch**: a short talk about who you are and what you offer, short enough for a ride in a lift.

- **Length:** 60 to 90 seconds out loud, about 150 to 200 words. Time yourself.
- **Shape:** now, before, why this job. Then stop and let them ask.
- **Honest:** Orbit is a project you built yourself, to learn, on a real server, with real measurements. Say so ("in a project of my own, I ..."): the numbers are yours, and they hold up to questions.
- **Not memorized word for word.** Learn the parts and the numbers, and say it a little differently each time, so that it does not sound recited.

This is version 1. Rewrite it after every phase, and keep the old versions at the end of the file.

## Now

_One or two sentences: what you do today, and what you are good at. Start with the headline you want them to remember._

## Before

_Two or three steps from your past that led here. Each one with one proof: something you built, a result, a number. Leave out what does not lead to this job._

## Why this job

_One or two sentences: why this kind of job, and why this company. Write one version for each kind of job you apply for._

- Data engineering: _..._
- AI engineering: _..._
- Machine learning engineering: _..._

## Hooks

_Two or three things you want them to ask about next, each mentioned in the pitch in one sentence. Whatever you mention, they will ask about, so mention what you can talk about for ten minutes. For example: the client that survives errors, or the measured choice about thinking._

## The whole pitch

_Join Now, Before and Why this job into one text of 150 to 200 words. Read it out loud with a timer on your phone._

Time out loud: ___ seconds

---

## Story 1, in four parts (STAR)

**STAR** stands for Situation, Task, Action, Result: the four parts of a story about something you did. Build this one from the work of phase 00. Choose one of the two below (or both, as stories 1 and 2), and use the real numbers listed under it.

**A. A client that survives errors** ('A client that survives errors'). Facts from the page:

- The model server can be restarted, can hang, or can be busy; every program called it with a single try and no time limit.
- A test line that breaks 3 requests in 10: a plain call answered 14 of 20 questions; the client answered 20 of 20, at the price of 35 requests and 33.6 s instead of 24.3 s (with the real model).
- Decisions: a time limit for every attempt, up to 4 attempts, waits that double (0.5, 1, 2 s ...) with a random part, never retry a wrong request (422), wait as long as the server asks (`Retry-After`), the same idempotency key for every attempt.
- A finding: a client that gives up after 2 s does not stop the server; the next request waited 16.29 s. With streaming the server stops, and the next request waited 0.23 s.

**B. Thinking on or off?** ('Thinking models and choosing a model'). Facts from the page:

- Finance asked whether to switch on the model's "thinking" for the assistant, after a vendor's sales pitch.
- 16 questions, each asked 3 times with thinking on and off. Easy questions: 24 of 24 right both ways, 2.9 s against 23.0 s per answer. Hard questions: 17 of 24 without thinking, 21 of 24 with it, 17.3 s against 160.6 s per answer, and 320 s for the slowest.
- A model five times smaller was as good on easy questions (1.2 s per answer), but not on hard ones (14 of 24).
- The decision: thinking off for chat; thinking on only for hard work that nobody waits for.

### Situation

_One or two sentences: where, what was wrong or unknown, and why it mattered to someone._

### Task

_One sentence: what you had to achieve. Your part, with "I"._

### Action

_Three or four decisions you made, each with its reason. This is the longest part. Say "I", not "we"._

### Result

_Before and after, as numbers, and what it cost. Then one sentence: what you learned, or what you would do differently._

Time out loud (aim for under 2 minutes): ___ seconds

**Questions this story can answer:** _list two or three, for example "Tell me about a time you made a system more reliable", "Tell me about a decision you made with data"._

---

## Old versions

_Paste each old pitch here with its date when you rewrite it._
