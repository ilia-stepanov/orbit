# Schema review: checklist

Use this sheet when someone asks you to review a schema (a set of tables with their columns, keys and types), at work or in an interview ("here is our schema, what would you change?"). It follows the page *From a business question to a schema*, which reviews a badly built ads schema with it. Copy the file for each review, for example `cp interview/designs/schema-review-checklist.md interview/designs/review-ads.md` (`cp` copies a file).

**Words used below.** The **grain** of a table is what one of its rows stands for ("one row per click"). A **fact table** holds one row per event, with numbers to add up (**measures**); a **dimension table** describes who, what, where and when. A **primary key** is the column (or columns) whose value names exactly one row; a **foreign key** is a column whose value must exist in another table. **NULL** is the database's mark for "no value". A **ratio** is one number divided by another, such as clicks ÷ impressions. A **data dictionary** is the list of every table and column with its meaning and unit. **Reconciliation** is comparing a table with its source (counts, sums to the cent) to prove nothing was lost or counted twice.

**Two rules for the whole review.** First, start from the questions the schema must answer, not from the columns. Second, every comment carries evidence (a number, a query, an example row), so that the author can check it instead of having to trust you.

**Run the cheap checks first.** `uv run python -m orbit.star.review <schema>` lists the faults that names and types reveal (no primary key, a key without a foreign key, a nullable key, JSON, dates as text, time without a zone, money as a floating-point number, stored ratios, missing descriptions). Spend your own time on what no script can see: the grain, the meaning of each number, and whether the questions can be answered.

## 0. What must the schema answer?

- **The goal of the people who use it, in one sentence:** _"advertisers want to know what their money bought" ..._
- **Three to five questions it must answer, as a person would ask them:** _"what did a purchase cost me, per campaign, last week?"_
- **The numbers behind those questions, each with its exact definition:** _numerator, denominator, which rows count, which time window, which clock._
- **For each number, can you write the query on this schema?** _If not, that is your first and most important comment._

## 1. Grain

- [ ] Each table states its grain in one sentence ("one row per ..."), in its description.
- [ ] Each table has exactly one grain: no total rows next to detail rows, no weekly rows next to daily rows, no numbers of a coarser grain (an order's total) copied onto finer rows (its items).
- [ ] The primary key matches the grain, and stops the same row from being loaded twice.
- [ ] Each business process (showing an ad, clicking, buying, assigning a user to a group) has its own fact table.

## 2. Keys and links

- [ ] Every table has a primary key.
- [ ] Every column that points to another table is declared as a foreign key.
- [ ] Foreign keys are NOT NULL; an unknown value points to an "unknown" row instead of to nothing.
- [ ] Ids are never reused: not for another thing of the same kind (a deleted campaign's id given to a new one), and not across kinds in one column (click 17 and impression 17 in the same `id` column).
- [ ] Things are linked by ids, not by names: names change, and one campaign renamed becomes two.

## 3. Types

- [ ] Days are `date`, moments are `timestamptz` (a moment stored in UTC), never text and never `timestamp` without a time zone.
- [ ] Money is `numeric` (exact decimals), never `real` or `double precision`.
- [ ] Facts live in typed columns, not inside a JSON document. JSON is fine for a raw copy of what a source sent, next to the typed columns, not instead of them.
- [ ] Codes have a CHECK or a lookup table, so that `imp` and `IMP` cannot both exist.

## 4. Numbers

- [ ] Additive parts are stored (clicks, impressions, spend); ratios and averages (CTR, CPA, an average price) are computed in the query from those parts.
- [ ] Every number says its unit (reais or cents, seconds or milliseconds) and its rule (which window, valid clicks only or all).
- [ ] A rule that changes (an attribution window, a fraud filter) is a column or a new row, never a silent change of what an old column means.

## 5. Time

- [ ] There is a calendar (a date dimension) or at least a real date column to join it to.
- [ ] One clock for all moments, said in the dictionary.
- [ ] Numbers whose window has not closed yet (purchases within 7 days of a click made yesterday) are marked, or left out of comparisons.

## 6. Experiments (if the schema holds A/B tests)

- [ ] Assignment is a table with one row per experiment and unit (user), primary key on both: a user is in one group only.
- [ ] Assignment happens at eligibility, before the groups see anything different; the group is never copied onto every event.
- [ ] Exposure (the first moment the groups differ) is logged in every group, the control too.
- [ ] Each experiment is written down before it starts: unit, eligibility, exposure, start, end, primary metric, guardrails.

## 7. Documentation and trust

- [ ] Every table and column has a description (a data dictionary can be printed: `uv run python -m orbit.star.review --dictionary <schema>`).
- [ ] The model is reconciled with its source at a shared grain, with a tolerance, and the check runs with every load.

## 8. Writing the comments

For each finding, one short paragraph:

1. **What works**, honestly, when something does: _"Having one row per campaign per day makes the dashboard fast."_
2. **The risk, with evidence:** _"The TOTAL rows sit next to the daily rows, so `sum(impressions)` gives 329,071 against 161,421 in the event log."_
3. **A concrete suggestion:** _"Could the totals come from a query, and the table keep only daily rows, with a primary key on (campaign_id, day)?"_
4. **A question, when you may be missing context:** _"Was there a reason to keep the totals in the table, such as a tool that cannot sum?"_

Talk about the schema, never about the person ("this column", not "you"). Sort the comments by harm: first what gives wrong numbers, then what will break later, last what is only untidy. Say which ones block and which are suggestions.
