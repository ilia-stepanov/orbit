# Results: text-to-SQL version one on twenty questions of our own

These twenty questions (`questions.json`) are **not the exam**. The exam of 'An exam made of your
own queries' is built from the question library of the SQL phases, which this page does not
look at. Twenty questions show the kinds of mistakes; they cannot tell two prompts apart when
the scores differ by one or two answers ('Is the difference real?').

Setup: Qwen3-8B on our model server (one Tesla V100, fp16, thinking off), temperature 0, one
run per variant (a second run of v1 with `--fresh` gave the same SQL for 20 of 20 questions).
Database: a copy of the shop's database with the reader account (the commands are the same on
`orbit`). Answers are "right" when the code's comparison says so (`same_table` in
`measure.py`), or when our reading in `readings.json` says the answer is right in another
shape (for example the month as `11` instead of `2017-11-01`).

## The twenty questions

```
uv run python labs/108-text-to-sql-version-one/measure.py run --variant v1     # and json, names-only, plain, mysql-prompt
uv run python labs/108-text-to-sql-version-one/measure.py report
```

| Variant | What changes | Right of 20 | Needed a repair | Ran but wrong | Model s per try (median) | Reply tokens (median) | Prompt tokens (median) |
|---|---|---|---|---|---|---|---|
| v1 (the product) | fence, column types, PostgreSQL named, today = 2018-09-01 | 15 | 0 | 5 | 2.7 | 46.5 | 517 |
| json | the SQL comes in a JSON object the server enforces | 13 | 0 | 7 | 1.9 | 32.5 | 522 |
| names-only | no column types | 15 | 1 (q07, still wrong) | 5 | 2.8 | 48 | 441 |
| plain | no PostgreSQL line, no today | 14 | 0 | 6 | 2.0 | 33.5 | 427 |
| mysql-prompt | the prompt says MySQL by mistake | 16 | 0 | 4 | 2.4 | | |

Every reply of every variant held usable SQL (no "no SQL" failures in either format).

The mistakes of v1 (from `readings.json`):

| Question | Kind | What the query did |
|---|---|---|
| q03 different people | misunderstood word | counted visitors of the made-up `events` table, with an invented event type and year (answer 0) |
| q07 items per category | misunderstood word | counted orders, not items |
| q09 last 7 days | date: no shop today | `CURRENT_TIMESTAMP - INTERVAL '7 days'` although the prompt gives today (answer 0) |
| q11 average delivery days | misread the question | one row per order, no average |
| q19 arrived late | data meaning | compared times, so an order delivered at 15:00 on the promised day counts as late (7,827 instead of 6,535) |

Other kinds seen in the variants: wrong join (json q12, city from `geolocation`, 21.2 s in the
database), extra filter (json q16, only delivered orders), dialect detail (json and plain q11,
`EXTRACT(DAY FROM avg interval)` keeps the whole days: 12 instead of 12.5).

Time per question with v1 (model + database): median 2.78 s, longest 8.66 s; database median
0.019 s. A rerun from the cache: 2.8 s for all twenty (`time ... run --variant v1`).

## The dialect probe

```
uv run python labs/108-text-to-sql-version-one/measure.py probe --variant plain   # and v1, mysql-prompt
```

| Variant | Ran in the end | Try 1 | Try 2 | Try 3 |
|---|---|---|---|---|
| plain | 10 of 10 | 10 of 10 ran | | |
| v1 | 10 of 10 | 8 of 10 ran | 2 of 2 ran | |
| mysql-prompt | 7 of 10 | 7 of 10 ran | 0 of 3 ran | 0 of 3 ran |

With the prompt that said MySQL the model wrote `DATE_FORMAT(..., '%Y-%m')` (MySQL),
`JULIANDAY(...)` (SQLite) and `GROUP_CONCAT(... SEPARATOR ', ')` (MySQL), and repeated the
same query after each error. Without any dialect line it wrote PostgreSQL every time. Two
queries ran but were wrong: p05 used `EXTRACT(DOW ...) IN (0, 1)` for Saturday and Sunday (0 is
Sunday and 1 is Monday in PostgreSQL; 28,156 orders instead of 22,847), and v1's repair of p10
read "the week of 2018-05-14" as the seven days that end on the 14th.
