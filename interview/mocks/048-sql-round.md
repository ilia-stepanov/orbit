# Mock round 2: the SQL round

From iteration 048, *Review: the SQL round*. One SQL task in fifteen minutes, on the shop's own database, said out loud as if an interviewer were listening. The layout is the one of [template.md](template.md). Your first round, three short questions, is in [019-sql-basics.md](019-sql-basics.md): look at its three weakest moments before you start, and watch for them today.

**The rules of the round:**

- Start a timer for 15 minutes. A plan for the time: about 3 minutes to restate, clarify and name the edge cases; about 2 to say the plan in steps; about 7 to write, one named step (a CTE, `WITH name AS (...)`) at a time, checking the rows of each step; about 3 to check the result and say what it would cost on more data.
- Talk the whole time. When you are stuck, say where you are stuck and how you would find out.
- Write your clarifying questions below first. Then look up the interviewer's answers at the start of *Answers: practice* on the iteration page, and read only the answers to the questions you asked. For anything else, say your own assumption out loud and write it down.
- Run your queries in psql (PostgreSQL's tool for typing SQL): `docker exec -it orbit-postgres psql -U orbit -d orbit`. `\d orders` shows a table's columns.
- Do not open the model solution (`sql/048-review-the-sql-round/mock_round.sql`, and *Answers: practice*) until the 15 minutes are over.

## The round

- **Date:**
- **Kind of round:** SQL, one task, 15 minutes
- **Recorded?** _yes / no. A voice recording on your phone shows every long silence._

## The task: the busiest week of every state

> For every customer state, the busiest week of 2018 so far: the day on which the seven-day moving average of orders was highest, with that average. Days without orders count as zero.

- **Time used:** ___ of 15 minutes (restate and clarify ___ · plan ___ · write ___ · check ___)
- **How I restated it:** _one sentence, in my own words_
- **Clarifying questions I asked:** _the questions that change the SQL: which orders count, which date, the period, what "week" means, what to do with ties ..._
- **Assumptions I said out loud:** _what I decided myself when nobody could answer_
- **Edge cases I named:** _days without orders, tiny states, ties at the top, the first days of January, the end of the data, the clock ..._
- **The plan I said before writing:** _the steps, each with its grain (what one row stands for)_
- **My answer:** _the query as I wrote it in the time, not the fixed version_

```sql
-- paste what you wrote
```

- **Result and check:** _how many rows, and how I checked them (the orders on my grid add up to the orders of the period; one small state checked by hand)_
- **What I said about the cost:** _what the query reads, and what would happen with a hundred times the data_
- **Score** (0 to 2 each): clarified ___ · correct ___ · edge cases ___ · explained out loud ___ · checked ___ · total ___ / 10

## After the round

**Compared with the model solution:** _which traps of mock_round.sql did my query fall into (no spine, avg() instead of sum / 7, ROW_NUMBER instead of RANK, the filter before the window)?_

**What went well:**

_One or two things to keep doing._

**The three weakest moments:**

1. _Where I went silent, got lost, or wrote something wrong, and why._
2. _..._
3. _..._

**Did a weak moment of round 1 come back?** _yes / no, which one_

**What I will practice before the next round:**

_One concrete thing per weak moment. A drill from the question library (`uv run python -m orbit.data.question_library --list`) that trains it: write its name here._
