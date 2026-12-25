# Mock round 1: SQL basics

From iteration 019, *Review: SQL basics*. Three SQL questions in fifteen minutes, on the shop's own database, said out loud as if an interviewer were listening. The layout is the one of [template.md](template.md).

**The rules of the round:**

- Start a timer for 15 minutes: about 5 minutes per question. When a question's time is up, say what you would do next, and move on.
- Talk the whole time: restate the question, ask your clarifying questions, name the edge cases, say your plan, then write.
- Write your clarifying questions below first. Then look up the interviewer's answers at the start of *Answers: practice* on the iteration page, and read only the answers to the questions you asked. For anything else, say your own assumption out loud and write it down.
- Run your queries in psql (PostgreSQL's tool for typing SQL): `docker exec -it orbit-postgres psql -U orbit -d orbit`. `\d table` shows a table's columns.
- Do not open the model solutions (`sql/019-review-sql-basics/mock_round.sql`, and *Answers: practice*) until the 15 minutes are over.

## The round

- **Date:**
- **Kind of round:** SQL, three questions, 15 minutes
- **Recorded?** _yes / no_

## Question 1: the top three categories in every state

> For every customer state, the three product categories that brought the most revenue. Do not use window functions.

- **Time used:** ___ of 5 minutes
- **Clarifying questions I asked:**
- **Assumptions I said out loud:**
- **Edge cases I named:**
- **My answer:**

```sql
-- paste what you wrote
```

- **Result and check:**
- **Score** (0 to 2 each): clarified ___ · correct ___ · edge cases ___ · explained out loud ___ · total ___ / 8

## Question 2: days without a delivery

> On which days from 1 January 2017 to 31 August 2018 did no order reach a customer?

- **Time used:** ___ of 5 minutes
- **Clarifying questions I asked:**
- **Assumptions I said out loud:**
- **Edge cases I named:**
- **My answer:**

```sql
-- paste what you wrote
```

- **Result and check:**
- **Score** (0 to 2 each): clarified ___ · correct ___ · edge cases ___ · explained out loud ___ · total ___ / 8

## Question 3: a dashboard row per state

> Build one row per customer state for a dashboard: the number of orders, the items sold, the money customers paid, and the average review score. Show the five states that paid the most.

- **Time used:** ___ of 5 minutes
- **Clarifying questions I asked:**
- **Assumptions I said out loud:**
- **Edge cases I named:**
- **My answer:**

```sql
-- paste what you wrote
```

- **Result and check:**
- **Score** (0 to 2 each): clarified ___ · correct ___ · edge cases ___ · explained out loud ___ · total ___ / 8

## After the round

**Total score:** ___ / 24

**What went well:**

_One or two things to keep doing._

**The three weakest moments:**

1. _Where I went silent, got lost, or wrote something wrong, and why._
2. _..._
3. _..._

**What I will practice before the next round:**

_One concrete thing per weak moment._
