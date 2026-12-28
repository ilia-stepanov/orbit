# Project deep dive: the follow-up questions

Started in iteration 115, *Review: text-to-SQL*. A **project deep dive** is the part of an interview in which you name one project and the interviewer asks deeper and deeper questions about it, for 20 to 45 minutes. Your walkthrough (the three-minute story, as in [`stories/the-handbook-assistant.md`](stories/the-handbook-assistant.md)) only opens it. What decides the round is the follow-ups. The question banks estimate how often they come: "why that approach over the alternatives?" about 55 AI engineering interviews in 100 (AI 456), "your actual role, and who made the decisions?" 50 in 100 (AI 455), "why this model, and which ablations?" about 40 machine learning interviews in 100 (ML 494), "a hard prompt-engineering problem you solved" 20 in 100 (AI 474).

This file has two parts. **The ladder** is the same for any project: eight kinds of follow-up, what each one checks, and the shape of a good answer. **Filled in** is the ladder for one project, the SQL assistant of phase 10, with the facts measured there. Copy that part for your other projects ([the handbook assistant](stories/the-handbook-assistant.md), [the late-delivery model](stories/the-late-delivery-model.md)) and for real projects of your own.

## The honest frame (read before every round)

- **Say what the project is, in the first sentence.** The SQL assistant is a **course project** of your own, built to learn, on your own server. Orbit is a made-up company, and its people (Maya, Ines, Noor, Ravi, Priya, Ada, Sam, Kenji) are made-up colleagues who write the tickets; there was no team, no manager and no real user. The data are public (Olist, a Brazilian marketplace, orders from 2016 to 2018) plus two made-up tables (visits and contacts). The model (Qwen3-8B) is real, and every number below was measured on that server.
- **Never put the course project into a story as if it were a job.** Interviewers dig; an invented team or user falls apart at the second question, a learning project told honestly holds up.
- **Only true facts about yourself.** The parts in *italics* are for you to write. If the pages, the code or the measurements were prepared with AI assistants, say so, and say exactly what you did: what you ran, checked, changed, and can explain line by line ([`stories/how-i-use-ai-assistants.md`](stories/how-i-use-ai-assistants.md)). This file never says what you did; only you can.
- **"I" for what you did, "the project" or "the plan" for the rest.** "I chose" only for a choice you really made.

## The ladder: eight follow-ups for any project

| # | The follow-up, in its usual words | What the interviewer checks | The shape of a good answer |
|---|---|---|---|
| 1 | "What exactly did you do?" "Who made the decisions?" | **Ownership**: your part, not the team's or the tool's | The parts you built or ran, one decision that was yours with its reason, what you did not do, said plainly |
| 2 | "Why this way and not another?" | That a decision had **alternatives** you weighed | Decision, alternative, evidence (a number from your run), limit (when the decision would be wrong) |
| 3 | "How do you know it works?" | An evaluation you trust, and its holes | The exam, how it was kept fixed, the score with its range, what the exam cannot see |
| 4 | "Which ablations did you run?" "Why this model?" | That you know what each part is worth | An **ablation**: one part removed or changed, everything else equal, the score before and after, and whether the difference is real |
| 5 | "What was the hardest problem?" "A hard prompt problem you solved?" | How you think when the obvious fix fails | The problem, the first fix that did not work and why, what worked, the number, what it taught |
| 6 | "Show me a failure." | Honesty, and that you read failures | One concrete wrong answer, its kind, its cause, what you changed or why you left it |
| 7 | "What would you do differently?" "What breaks at ten times the size?" | Judgment after the fact | Two or three changes, each tied to a measured weakness, not to a wish |
| 8 | "What did tools or AI assistants do?" | That you can stand behind the work | What you handed over, how you checked it, what you would not hand over |

For rung 4, build the table first: [`ablation-table.md`](ablation-table.md) has the template, one change per row against a baseline, with the late-delivery model as a worked example.

**Timing.** About 30 to 60 seconds per answer, then stop; the interviewer asks for more. A number in every answer. "I do not know; here is how I would find out" is a fair answer; silence and invention are not.

**Scoring yourself** (the rule of the mock rounds): 2 points if the answer had its shape and a correct number; 1 if the core was right but the number, the alternative or the limit was missing; 0 if it was vague, wrong or invented.

## Filled in: the SQL assistant (phase 10, "Ask the data")

*The facts, each with the page that measured it. Write your own sentence under each rung.*

**The one-line project:** a question about the shop in plain English goes in; the model writes one SQL query; a safe tool checks it and runs it with a read-only account; code computes and checks the answer, and the user gets the table, the query, where the numbers come from and a short explanation.

### 1. What exactly did you do?

- *Your part, in two or three sentences, true for you. Prompts: which pages did you work through? Which commands did you run yourself, and did your numbers match the pages? Which code did you read until you could explain it? Which decision would you defend as yours, and which did you take from the plan?*
- *What you did not do: for example "I did not choose the model; it was chosen in phase 00", "the exam questions were mine from the SQL phases" (only if you wrote them).*

### 2. Why this way and not another?

*Pick three, and say each in four parts. The evidence is measured; the limit is yours to say.*

| Decision | Alternative | Evidence | Limit |
|---|---|---|---|
| Numbers from the database, not from documents | put the report tables into the search index | lookups 5 of 5 from documents, aggregations 0 of 18 (1 of 18 with the whole table in the prompt); SQL 23 of 23 ('Documents or database?') | single values in text are fine from documents |
| A fence of five layers before the model writes anything | tell the model "only SELECT" | 14 of 17 attacks stopped by the parser check, the other three by the timeout, the row limit and the database; each layer alone refused the writes (codes 42501, 25006, 57014); 87 of 87 verified queries still passed ('A safe SQL tool') | the fence stops harm, not wrong answers |
| Score by result, not by text | exact match of the query text | version one: 0 of 44 exact matches, 1 of 44 right results ('An exam made of your own queries') | a wrong query can match by coincidence; test suites of several databases catch it |
| Business definitions in the prompt, no sample rows | descriptions alone; all five layers | revenue with the right column 0 of 11 → 11 of 11 with definitions; descriptions alone summed payments in 9 of 11; samples cost 2,905 tokens and helped nothing ('The schema as context') | 4 of 44 against 1: not proven alone (p 0.25) |
| Three examples chosen by meaning, as chat turns | none, fixed, random, by shared words, one, five | 4, 5, 4, 8, 4, 7 of 44 against 10 of 44 ('Examples that fit the question') | the gain needs a solved question of the same pattern (no siblings: 3 of 44) |
| Repair hints written by code | rules in the system prompt, five tries, thinking mode | queries that ran 31 → 38 of 44, nothing broke; the rules broke 3 questions that ran before; thinking 24 times slower and 0 of 9 right ('Where the SQL goes wrong') | the score moved 10 → 11, not proven (p 1.0) |
| Code computes and checks every number | let the model write the totals | 4 of 43 explanations held a made-up number, all removed by the check ('Numbers you can trust: tables and charts') | a sentence of allowed numbers can still be wrong |

*Your three, in your words:*

1. *...*
2. *...*
3. *...*

### 3. How do you know it works?

- An exam of 44 of my own verified questions from the SQL phases, split once with a seed, hashes on every entry, ten written comparison rules; the other 43 are the only solved examples the model may see ('An exam made of your own queries').
- The scores along the phase, strict: 1 → 4 → 10 → 11 of 44. Version one against the final product: 11 better, 1 worse, sign test p = 0.006 ('Review: text-to-SQL', theory part 2). 11 of 44 is 25%, with a 95% range of about 0.12 to 0.38.
- The holes, said before they are asked: the questions are hard (window functions, sessions, made-up tables), written by one person; 43 of 44 have a sibling in the examples; a wrong query can match by coincidence; one right answer failed on a number rounded twice.
- *Your sentence: what would you need before you trusted it with a board meeting?*

### 4. Which ablations? Why this model?

- **Ablations run in this project**, each one change, everything else equal, one run at temperature 0: the five layers of the schema description, alone and added up (9 variants); four ways of choosing examples; one, three and five examples; three examples with the question's own folder removed (3 of 44 against 10, 7 better and 0 worse, p 0.016, the one difference of that page the sign test calls real); code fence against JSON (1 against 1 of 44); with and without column types; the dialect line against a prompt that named MySQL; thinking mode on 9 questions ('The schema as context', 'Examples that fit the question', 'Text-to-SQL, version one', 'Where the SQL goes wrong').
- **Why Qwen3-8B:** chosen in phase 00 with the checklist of 'Thinking models and choosing a model': open weights under Apache 2.0, 16.4 GB of weight files that run in fp16 on one V100 of our server, so the shop's data and schema never leave it. **No other model was compared in this phase**: say so, and name the ablation you would run (Qwen3-1.7B, or a larger model, on the same exam with the same caches).
- *Your sentence: which ablation surprised you most, and why?*

### 5. The hardest prompt problem

*Pick one, and tell it in about a minute: the problem, the first fix that failed, what worked, the number, what it taught.*

- **"Revenue" in the model's head.** The model summed what customers paid. A column description said `payment_value` is "NOT the shop's revenue", and the model still summed it in 9 of 11 revenue questions. Written as a business definition, a rule for a word of the question, it used the item prices in 11 of 11 ('The schema as context'). What it taught: a fact about a column and a rule for a word are read differently.
- **The repair loop that repeated itself.** 22 of 39 errors on the stuck questions were the same error as the try before. Six PostgreSQL rules in the system prompt broke 3 questions that ran before; a hint written by code, added only when PostgreSQL refused, made 38 of 44 queries run instead of 31 and could not touch a first try ('Where the SQL goes wrong'). What it taught: a change that acts only on failures cannot break successes.
- **"Today" in data that end in 2018.** "Never CURRENT_DATE or now()" in the prompt, and the model wrote `CURRENT_TIMESTAMP` and got 0 ('Text-to-SQL, version one'); the answer step now stops any query that uses the server's real clock ('Numbers you can trust: tables and charts'). What it taught: a prompt is a request; a check in code is a rule.
- *Your choice, and your one sentence of what you learned:*

### 6. Show me a failure

- *One wrong answer, with its kind and its cause. Candidates:* "the five categories with the most items sold" counted orders, not items, ran without an error and was never repaired ('Text-to-SQL, version one'); the funnel per device copied its sibling example and ignored "in order" ('Examples that fit the question'); "last month" answered with July, stopped by the period check ('Numbers you can trust: tables and charts').

### 7. What would you do differently?

*Two or three, each tied to a measured weakness:*

- *a split that keeps some patterns out of the examples, to measure new kinds of question (the sibling finding);*
- *more questions, from more people, closer to real requests (44 questions show only one-sided gains of about six);*
- *a test suite of several databases against coincidences;*
- *a second model on the same exam;*
- *defined metrics (a semantic layer) and rights per person before more users (see [`designs/company-analytics-assistant.md`](designs/company-analytics-assistant.md)).*

### 8. What did tools or AI assistants do?

- *See [`stories/how-i-use-ai-assistants.md`](stories/how-i-use-ai-assistants.md). Only what is true for this project.*

## Practice log

| Date | Follow-up | Seconds | What I missed | Score (0–2) |
|---|---|---|---|---|
| | | | | |
