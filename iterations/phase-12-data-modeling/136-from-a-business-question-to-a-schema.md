# 136 · From a business question to a schema

`DE` · `Build` · [Phase 12: Tables built for questions](README.md) · 30 minutes

**Goal:** design tables the right way round: start from what the business wants to know, turn it into numbers with exact definitions, find the business processes that create those numbers, and only then draw tables. Do it twice for Orbit's new ads in the feed: once for the advertisers (impressions, clicks, purchases, money, and which click gets the credit for a purchase), once for the product team's experiment that moves the first ad higher up the feed (who is in which group since when, and what an honest readout needs). Build both models in PostgreSQL with made-up data, read the metrics from them with real queries, check the model against the ad server's bill, and print its data dictionary. Then review a badly designed schema of the same data, fault by fault, with a number for each, and write the review comments kindly.

**You will learn:** why a model starts from questions and not from the data you happen to have; what product sense is; what a north-star metric, an input metric and a guardrail metric are, and how to write a metric so that two people compute the same number; how a metric points to a business process and a process to a fact table; the conceptual, logical and physical model, shown on one example; the grain of each fact of an ad business, where the money lives, and what an attribution window is; the tables an A/B readout needs, the difference between eligibility and exposure, and four ways to read an experiment, one right, one sharper and three wrong, with numbers; what a data dictionary is and how to keep it inside the database; how to reconcile a model with its source at a shared grain; and how to review a schema: the eleven usual faults, a script that finds the cheap ones, and how to write a comment that helps.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run ...` runs a command with them ('Setup and first LLM call').
- **The database and psql:** PostgreSQL runs in the container `orbit-postgres` with the shop's tables ('Meet the data: load the shop into Postgres'); psql is its own tool for typing SQL.
- **Primary key, foreign key:** a primary key is the column whose value names one row; a foreign key is a column whose value must exist in another table ('Keys and normal forms').
- **Grain, fact table, dimension table:** the grain is what one row stands for; a fact table holds one row per event with numbers to add up (measures); a dimension table describes the who, what and when ('Grain, facts and dimensions'). A ratio such as a rate is non-additive: store its top and bottom, divide at the end.
- **Star schema, reconciliation:** a fact table with dimensions around it; the shop's is built in the schema `star`, and its build compares its totals with the shop's to the cent ('A star schema for the shop').
- **DAU, MAU, retention, funnel, conversion:** daily and monthly active users, the share who come back, the steps towards a goal and the share who reach the last one ('Product metrics: active users, retention, churn', 'Funnels and pivots').
- **Attribution, A/B test, guardrail metric:** deciding which channel gets the credit for a sale ('Time, dates and missing days'); splitting users at random into two groups that differ in one thing; a number that must not get worse while you improve another ('From a business goal to an ML task').

> **From Ravi, head of ads:** Next month Orbit starts selling ads in the feed, and the product team wants to test showing the first ad higher up. Last time we built the tables first and asked the questions later: we still have a report table that nobody trusts, and an experiment whose result nobody could explain. This time, please start from what advertisers and the product team need to know, show me the tables that answer it, and tell me, kindly, what is wrong with the old ones.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read how a question becomes a metric, a process and a table, and how to review a schema | 5 min |
| [Practice](#practice) | Build the ads and experiment model, read its metrics and readouts, review the bad schema | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the four design steps and the rule for ratios of 'Grain, facts and dimensions', the shop's star and its checks ('A star schema for the shop'), product metrics, funnels and attribution from the SQL phase. Two come from further back: proxy metrics ('From a business goal to an ML task') and the price of errors ('The threshold is a business decision'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 136` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **grain** of a table is what one of its rows stands for; a **fact table** holds events with numbers, a **dimension table** their descriptions; a **metric** is a number a team watches.

**1.** *(review: 'Grain, facts and dimensions')* Kimball and Ross design a table for analysts in four steps. In which order?

- A. Choose the business process, declare the grain, choose the dimensions, choose the facts
- B. Choose the facts, choose the dimensions, declare the grain, choose the business process
- C. Choose the dimensions, choose the facts, declare the grain, choose the business process
- D. Declare the grain, choose the facts, choose the business process, choose the dimensions

**Your answer:**

**2.** *(review: 'Grain, facts and dimensions')* A summary table must let analysts compute the average item price of any group of categories later. What should each of its rows store?

- A. The average price of its category
- B. The median price of its category
- C. The sum of the prices and the number of items, so that any group's average is the sum of sums divided by the sum of counts
- D. The highest and the lowest price of its category

**Your answer:**

**3.** *(review: 'A star schema for the shop')* In the shop's star, `order_id` stays in `fact_order_items` as a plain column, with no table of its own. What is such a column called?

- A. A junk dimension
- B. A role-playing dimension
- C. A snowflaked dimension
- D. A degenerate dimension

**Your answer:**

**4.** *(review: 'A star schema for the shop')* `fact_order_items` has three date keys (purchase, promised delivery, delivery), and all three point to the same `dim_date`. What is `dim_date` in this use?

- A. A junk dimension
- B. A role-playing dimension: one dimension used in several roles by the same fact table
- C. A degenerate dimension
- D. Three copies of the calendar, one for each date

**Your answer:**

**5.** *(review: 'A star schema for the shop')* Before it commits, the build compares the star with the shop: 112,650 items, revenue 13,591,643.70 to the cent. What happens if one number differs?

- A. It prints a warning and commits anyway, so that reports are not delayed
- B. It raises an error before the commit, the transaction is rolled back, and the old tables stay as they were
- C. It deletes the shop's tables, which must be wrong
- D. It runs again until the numbers agree

**Your answer:**

**6.** *(review: 'Product metrics: active users, retention, churn')* In July 2018 the stickiness of the shop was the average DAU divided by the MAU: 5,488 ÷ 58,558 = 0.094. What does that say?

- A. On a typical July day, 9.4% of July's visitors came to the shop
- B. 9.4% of July's visitors came back in August
- C. 9.4% of July's visitors paid for something
- D. The shop had 9.4% more visitors in July than in June

**Your answer:**

**7.** *(review: 'Funnels and pivots')* What must a funnel (the steps towards a goal, with how many reach each) decide before any SQL is written?

- A. The colors of its chart
- B. Which step loses the most people
- C. Its unit, what is counted at each step (a visitor, a visitor on a day, a visit), because the unit changes the answer: 14.48% per visitor, 4.93% per visitor-day
- D. Only the order of the steps

**Your answer:**

**8.** *(review: 'Time, dates and missing days')* A buyer first came to the shop from social media on a Saturday, came back from a search on Monday and paid. Under **last-touch** attribution, which channel gets the credit for the sale?

- A. Social media
- B. Half to each
- C. Search
- D. Direct

**Your answer:**

**9.** *(review: 'From a business goal to an ML task')* What is a **proxy metric**, and what is its danger?

- A. The business metric measured a second time, to check it
- B. A number that must not get worse while another one improves
- C. The score of the baseline, which every model must beat
- D. An easier or faster number expected to move with the business metric; it can improve while the business metric does not

**Your answer:**

**10.** *(review: 'The threshold is a business decision')* The late-delivery model's threshold was chosen by the money it saves, not by accuracy. Why?

- A. Accuracy cannot be computed on probabilities
- B. Money is easier to compute than accuracy
- C. Accuracy always picks the threshold 0.5
- D. The errors cost different amounts (a missed late order R$ 80, a false alarm R$ 5), and accuracy counts every error the same

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How a question turns into tables, shown on Orbit's ads and on one experiment, and how to review a schema someone else built. Every new word is explained the first time it appears. Every number comes from `build.py` in [`sql/136-from-a-business-question-to-a-schema/`](../../sql/136-from-a-business-question-to-a-schema/), run on our server, with its output in [`results.md`](../../sql/136-from-a-business-question-to-a-schema/results.md). The data is **made up** by a script with a fixed seed: Orbit's feed and ads do not exist, and no public dataset has users, ads and an experiment together. The numbers show the shape of the problems, not a real business.

### 1. Start from the question, not from the data

The usual way tables get built: someone looks at what the systems already log, copies it into tables, and later asks what can be answered. The result is Ravi's old report table: it holds what was easy to write, not what anyone needs. The other way round starts from the people who will read the numbers:

```
goal  →  questions  →  metrics (exact definitions)  →  business processes  →  grain  →  tables
```

A kitchen is planned the same way: from what you will cook, not from the pans you happen to own. Each arrow is one step:

1. **Goal:** what the people who will use the tables want, in one sentence. Advertisers: "know what my money bought". The product team: "people enjoy the feed, and ads do not spoil it".
2. **Questions:** three to five, the way a person asks them. "What did one purchase cost me last week, per campaign?"
3. **Metrics:** each question becomes a number with an exact definition (part 2).
4. **Business processes:** the activities that create the data a metric needs (Kimball's first step, from 'Grain, facts and dimensions'): showing an ad, clicking it, buying, using the feed, putting a user into a group.
5. **Grain and tables:** one fact table per process, its grain declared, then the dimensions it needs (parts 3 to 6).

**Product sense** is the skill behind steps 1 to 3: understanding what a product is for, who uses it and how it earns money, well enough to say which numbers show that it works. Interviewers test it before any modeling ("you run the feed: what would you measure?"), because a perfect schema for the wrong numbers is worthless. A quick test of product sense: for every metric you propose, say what decision would change if it went up or down. A metric that changes no decision is decoration.

### 2. Metrics: a north star, the inputs that move it, and guardrails

A **metric** is a number computed the same way every time, from data, to watch something that matters. Teams organize their metrics in three roles:

- **North-star metric:** the one number the whole product steers by, chosen because it captures the value users get, not only the money the company makes, and because it moves slowly enough to trust. For a feed: **weekly engaged users**, the users active on at least 3 different days of a week.
- **Input metrics:** the smaller numbers that move the north star and that one team can act on: how many users are active at all, sessions per active user, positions viewed per session (how far people scroll), retention ('Product metrics: active users, retention, churn').
- **Guardrail metrics:** numbers that must not get worse while you push the others. For ads in a feed: **ad load** (ads per 100 positions viewed: how much of the feed is ads) and positions viewed per user. If ads earn more because people see less of their friends' posts, the north star will fall later.

Drawn as a tree, with week 45 (2 to 8 November) of our made-up feed, from `engagement.sql`:

```
weekly engaged users: 4,845  (56.8% of the 8,525 weekly active users)
├── weekly active users: 8,525
├── sessions per active user: 5.46
├── positions viewed per session: 7.16
└── guardrail: ad load 11.12 ads per 100 positions
```

In weeks 47 and 48, when half of the users get the experiment of part 5, positions per session fall from 7.16 and 7.07 to 6.74 and 6.76, and ad load rises from 11.12 and 11.07 to 14.01 and 14.06. The tree shows at once that the experiment changes a guardrail.

**A metric is a definition, not a name.** "Engagement" means nothing until four things are written down, the same way 'Funnels and pivots' fixed the unit of a funnel:

| Part | Weekly engaged users | Click-through rate (CTR) |
|---|---|---|
| Unit counted | a user | an impression (an ad shown on a screen) |
| Rule | active on 3 or more different days of the ISO week | a valid click (not thrown out by the fraud filter) divided by impressions |
| Time window and clock | ISO week, Monday to Sunday, in UTC (the world's reference clock) | the day of the impression |
| What is left out | robots, Orbit's employees | invalid clicks |

Two analysts with this table compute the same number; two analysts with only the word "engagement" compute two. Choosing and defending a north star for a whole company is the subject of 'The one number to steer by'; here it is the starting point of the tables.

### 3. From metrics to processes to fact tables

Every metric is computed from events, and every event comes from a business process. Writing them side by side gives the list of fact tables before a single column is drawn:

| Metric | Business process | Fact table | Grain: one row per ... |
|---|---|---|---|
| active users, sessions per user, positions per session | using the feed | `fact_feed_session` | feed session (open to leave) |
| impressions, ad load, CPM spend | showing ads | `fact_ad_impression` | ad shown on a screen |
| clicks, CTR, CPC spend | clicking ads | `fact_ad_click` | click (at most one per impression) |
| purchases, purchase value | buying at an advertiser | `fact_conversion` | purchase, as the advertiser reports it |
| purchases credited to ads, CPA, ROAS | deciding which click gets the credit | `fact_conversion_credit` | purchase, rule and window |
| experiment groups, users per group | putting users into groups | `fact_assignment` | experiment and user |
| the first moment a user meets the change | reaching the changed part of the feed | `fact_exposure` | experiment and user |

The dimensions follow from the metrics' "by": per campaign (`dim_campaign`, with its `dim_advertiser` and `dim_ad`), per user (`dim_user`), per day (`dim_date`), per experiment and group (`dim_experiment`, `dim_variant`). A metric with no process behind it is a warning: the data to compute it is not collected yet, and the first fix is in the product, not in the warehouse.

### 4. Three levels of a model, on one example

A model is drawn at three levels of detail, each for a different reader. The click of an ad, at all three:

**Conceptual model:** the things the business talks about and how they are linked, in its own words, without columns. For people who know the business, not databases. An advertiser runs campaigns; a campaign has ads; a user sees an ad in an impression; an impression may get a click; a user buys at an advertiser; a purchase may be credited to a click.

```mermaid
erDiagram
    ADVERTISER ||--o{ CAMPAIGN : runs
    CAMPAIGN ||--o{ AD : has
    USER ||--o{ IMPRESSION : sees
    AD ||--o{ IMPRESSION : "is shown in"
    IMPRESSION ||--o| CLICK : "may get"
    USER ||--o{ PURCHASE : makes
    CLICK ||--o{ PURCHASE : "may be credited with"
```

Read the crow's feet ('Drill: model five businesses' uses the same marks) as "one campaign has zero or many ads; one impression gets zero or one click".

**Logical model:** every entity with its attributes, its key and its links, but still independent of any database: no types, no indexes. For the people who design and review. *Click: click id (key); the impression it belongs to (each impression at most one click); user; ad; moment; valid or not; cost.* Here the decisions are made: the grain ("one row per click"), what is a key, which links are one-to-many, which numbers are measures.

**Physical model:** the logical model written for one database, with everything that database needs: types, NULL rules, constraints, indexes. For the database and the people who run it. From [`model.sql`](../../sql/136-from-a-business-question-to-a-schema/model.sql):

```sql
CREATE TABLE modeling.fact_ad_click (
    click_id       bigint         PRIMARY KEY,
    impression_id  bigint         NOT NULL UNIQUE REFERENCES modeling.fact_ad_impression,
    user_id        bigint         NOT NULL REFERENCES modeling.dim_user,
    ad_id          integer        NOT NULL REFERENCES modeling.dim_ad,
    date_key       integer        NOT NULL REFERENCES modeling.dim_date,
    clicked_at     timestamptz    NOT NULL,
    is_valid       boolean        NOT NULL,
    cost           numeric(12, 6) NOT NULL DEFAULT 0 CHECK (cost >= 0),
    CHECK (is_valid OR cost = 0)
);
CREATE INDEX ON modeling.fact_ad_click (user_id, clicked_at);
```

Every logical decision became a rule the database enforces: `UNIQUE` on `impression_id` is "at most one click per impression" (a double tap is one click), `numeric` keeps money exact, `timestamptz` stores every moment on one clock, the last `CHECK` says an invalid click is never charged, and the index serves the attribution query of part 5. At Orbit's real size the physical model would add more, such as splitting the impression table by day (partitioning), and none of that changes the two levels above.

### 5. Case one: advertising

Four facts, four grains. The advertisers' questions need all of them, each at its own grain, because one ad shown can lead to zero or one click, and one click to zero, one or several purchases, days later:

- **Impression:** one row per ad shown. 161,421 rows in four weeks.
- **Click:** one row per click, pointing to its impression. 4,182 rows, of which 126 are invalid (thrown out by the fraud filter as robots or double taps: kept, marked, never charged).
- **Conversion:** one row per purchase at an advertiser, as the advertiser reports it (usually with a small piece of code on its own website). 960 rows. This table knows nothing about ads: many people buy without ever clicking.
- **Credit:** one row per purchase, attribution rule and window: which click gets the credit. A derived fact, computed by [`attribution.sql`](../../sql/136-from-a-business-question-to-a-schema/attribution.sql).

**Where the money lives.** A campaign pays **per click** (CPC, cost per click) or **per thousand impressions** (CPM, cost per mille, Latin for thousand). So the charge sits on the row of the event that is charged: a CPM campaign's impression carries its cost (a bid of 15.00 per thousand is 0.015 per impression), a CPC campaign's valid click carries its cost. The spend of a campaign is the sum of both columns, each added up at its own grain.

**The metrics, read out loud.** With campaign 8 ("First order free delivery", paid per click at 2.00 reais), from `campaign_metrics`:

```
CTR  = valid clicks ÷ impressions          = 687 ÷ 27,013   = 2.54%
CPC  = spend ÷ valid clicks                = 1,374.00 ÷ 687 = 2.00 reais
CVR  = credited purchases ÷ valid clicks   = 136 ÷ 687      = 19.8%
CPA  = spend ÷ credited purchases          = 1,374.00 ÷ 136 = 10.10 reais
ROAS = value of credited purchases ÷ spend                  = 5.68
```

Read CPA (cost per acquisition) as "what one purchase cost the advertiser", and ROAS (return on ad spend) as "reais of purchases for each real spent". All five are ratios, so the tables store only their tops and bottoms (counts and sums) and the query divides at the end, the rule of 'Grain, facts and dimensions'.

**Which click gets the credit?** 'Time, dates and missing days' gave the credit for a sale to a channel by first or last touch. An ad business adds an **attribution window**: the longest time between a click and a purchase for the click to get the credit. Our rule is the common "last click": the latest valid click on any ad of the same advertiser, at most N days before the purchase. The same 960 purchases, three windows:

| Window | Credited purchases | Share of all purchases | Credited value (reais) |
|---|---|---|---|
| 1 day | 239 | 24.9% | 60,471.51 |
| 7 days | 476 | 49.6% | 123,358.07 |
| 28 days | 492 | 51.3% | 129,536.61 |

The window is a business rule, not a fact of nature: the same campaigns "sold" twice as much with 7 days as with 1 day. So the credit table stores the rule and the window as **columns**, with all three answers side by side, instead of one answer computed with whatever the setting was that day. About half of the purchases have no click at all within 28 days: those people bought without an ad, and no window gives the ads that credit.

**A window must close before it is read.** Purchases with 7 days of credit, per week of the click (`conversion_lag`): weeks 45 to 47 give 13.4%, 12.3% and 11.9% per click; week 48 gives 9.7%. Week 48 is not worse: its clicks of the last days have not had their 7 days yet when the data stops. It is the young-cohort trap of 'Product metrics: active users, retention, churn' again. The query marks such weeks (`window_still_open`), and a report leaves them out of comparisons or waits. Purchases that arrive days after the click are the subject of 'Conversions that arrive late'.

### 6. Case two: an experiment, and the tables its readout needs

The product team's experiment, `ads_earlier`: for half of the users (the **treatment** group), the first ad of the feed moves from position 6 to position 3; the other half (the **control** group) keeps the old layout. It runs for the last two weeks of the data. The question: does the change bring more ad clicks per user (the **primary metric**, the one number that decides), without making people scroll much less (the guardrail)?

An A/B readout needs five things in the model, each its own table:

1. **The experiment, written down before it starts** (`dim_experiment`): what is split at random (the **unit**: here a user), who may enter, the moment of assignment, the moment of exposure, start, end, primary metric, guardrails. Writing it first stops anyone from choosing the metric after seeing which one looks good.
2. **The groups** (`dim_variant`): control and treatment, with their planned shares, 50 and 50.
3. **Assignment** (`fact_assignment`): one row per experiment and user, with the group and the moment. The primary key on (experiment, user) makes "a user is in one group only" a rule the database enforces.
4. **Exposure** (`fact_exposure`): one row per experiment and assigned user, the first moment the two groups really differ for that user.
5. **The events** that the metrics count: the facts of part 5 and the feed sessions, already in the model. The readout joins them to assignment by user and keeps only events between the user's moment of entry and the end.

**Eligibility and exposure.** Two moments matter, and mixing them up is the classic trap:

- **Eligibility** is who can enter, and when: here every user who opens the feed during the experiment, assigned at that first feed session. At that moment the two groups have seen nothing different yet, so who gets assigned cannot depend on the change. 9,371 users were assigned: 4,726 control, 4,645 treatment (49.6%).
- **Exposure** is the first moment the groups differ for a user: position 3 coming on screen (an ad in the treatment, a post in the control). It is logged in **both** groups, the control too, as "would have seen the change here". 8,506 of the assigned users reached position 3.

The readout, from [`readout.sql`](../../sql/136-from-a-business-question-to-a-schema/readout.sql), every metric per user (the group's total divided by its users, so a heavy user and a light user each count once) and the **lift** (treatment ÷ control − 1; read it as "how much bigger the treatment is, in percent": 0.2799 ÷ 0.1947 − 1 = +43.8%):

| Readout | Users (control / treatment) | Treatment share | Clicks per user: lift | Positions viewed per user: lift |
|---|---|---|---|---|
| **Right:** every assigned user, events after assignment | 4,726 / 4,645 | 49.6% | **+43.8%** | **−5.3%** |
| **Also right, sharper:** users exposed in both groups, events after exposure | 4,325 / 4,181 | 49.2% | +46.2% | −4.3% |
| Wrong: as if assigned at the first ad seen | 3,469 / 4,181 | 54.7% | +17.2% | −16.8% |
| Wrong: assigned users, events of all four weeks | 4,726 / 4,645 | 49.6% | +22.3% | −0.6% |
| Wrong: exposed treatment against all of the control | 4,726 / 4,181 | 46.9% | +59.7% | −6.4% |

In the right readout, clicks per user rise from 0.1947 to 0.2799 and the ad revenue per user from 0.62 to 0.90 reais (+45.0%), while positions viewed per user fall by 5.3%: the change earns more and people scroll a little less. Whether that trade is worth it is a decision for the north star, and whether +43.8% could be luck is the subject of 'The first A/B test'. The three wrong readouts use the same data and the same events:

- **Assigned at the first ad seen.** Imagine the team had written the assignment row when a user first saw an ad, a common shortcut. The treatment shows its first ad at position 3, the control at position 6, so the change itself decides who gets a row: only users who scroll to 6 enter the control. The control becomes a group of keener scrollers (3,469 users against 4,181), the clicks lift shrinks to +17.2% and the guardrail looks three times worse (−16.8%). The counts give it away: 54.7% instead of the planned 50%. Such a gap is called a **sample ratio mismatch** (the groups' sizes differ from the plan by more than chance allows); testing for it properly is 'Is the split broken?'. Assigning at exposure is safe only when exposure happens at the same point in both groups, before they differ.
- **Events before assignment.** Counting all four weeks mixes in two weeks when both groups saw the same feed. The difference stays, the base doubles, and the lift halves to +22.3%. Only events after the user's moment of entry belong to an experiment.
- **Exposed treatment against all of the control.** Users who reach position 3 are the ones who scroll, and they click more anyway. Comparing them with every control user, keen or not, inflates the lift to +59.7%. The fix is the second row: log exposure in both groups and compare exposed with exposed, the **triggered analysis**. It leaves out the 865 users the change could not touch, so it is sharper, and still fair.

### 7. A data dictionary and a reconciliation

**Data dictionary.** A data dictionary is the list of every table and column with its meaning, unit and rules: what a new colleague reads before writing a query. Kept in a separate document, it drifts away from the tables within months. So ours lives in the database itself: every table and column of `model.sql` has a description written with `COMMENT ON` (PostgreSQL's command that attaches a text to a table or column), and every table's description states its grain. `uv run python -m orbit.star.review --dictionary modeling` reads them back from the catalog (PostgreSQL's own tables about tables) and prints the dictionary as Markdown, for example:

| Column | Type | NULL? | Key | Meaning |
|---|---|---|---|---|
| is_valid | boolean | no | | False when the fraud filter threw the click out; such clicks are never charged |
| cost | numeric | no | | What the advertiser is charged for this click, reais (valid clicks of CPC campaigns). Additive. |

Because the descriptions sit next to the columns, the change that adds a column is the place to describe it, and a test checks that no column of the model is left without one.

**Reconciliation.** 'A star schema for the shop' reconciled its star with the shop's tables (row counts and money to the cent) and refused to commit on any difference. An ad model has a better source to compare with: the ad server's **billing**, what each campaign was really charged per day, the source of truth for money. [`reconcile.sql`](../../sql/136-from-a-business-question-to-a-schema/reconcile.sql) brings the model to the billing's grain (one campaign on one day) and compares, with a `FULL JOIN` (it keeps rows that exist on only one side, so a missing day shows up instead of vanishing):

| | Impressions | Valid clicks | Spend (reais) |
|---|---|---|---|
| Billing (the source) | 161,509 | 4,058 | 12,788.43 |
| Our model | 161,421 | 4,056 | 12,779.37 |

Totals only say *that* something is off. The grain says *where*: one row, campaign 3 on 10 November, 707 impressions billed against 619 logged, 21 clicks against 19, 94.50 against 85.50 reais. The script that made the data lost three hours of that campaign's event log on purpose (an outage of the logging, while the ad server went on billing). The other 0.06 reais of the gap is rounding: the billing rounds each day's bill to the cent, our model keeps the exact cost per impression (0.0325 reais for a bid of 32.50 per thousand), and no single campaign-day differs by more than half a cent. That is why a reconciliation needs a **tolerance**, the difference you accept, written down: here none for counts and one cent per campaign-day for money. With it, the check finds the outage and ignores the rounding. In production it runs after every load, and a difference above the tolerance stops the load, as in the shop's build.

### 8. Reviewing a schema

A **schema review** is reading someone else's tables before they are used, and saying what will give wrong numbers, what will break later and what is only untidy. [`bad_schema.sql`](../../sql/136-from-a-business-question-to-a-schema/bad_schema.sql) builds a made-up "before" version of Ravi's data, the way tables get built in a hurry: one report table, `campaign_report` (campaign by name, day as text, impressions, clicks, a stored CTR, spend, conversions, a stored CPA), and one table for "all events", `events` (id, type, user, campaign, the user's group, a JSON document with the details, and a time without a zone). Each fault looked reasonable to somebody on the day it was made. The evidence comes from [`bad_review.sql`](../../sql/136-from-a-business-question-to-a-schema/bad_review.sql):

| # | Fault | What it does, measured |
|---|---|---|
| 1 | Campaigns stored by **name**, not by id | campaign 5 was renamed on 20 November: 9 names for 8 campaigns, and its numbers split in two |
| 2 | Days stored as **text** (`'16/11/2026'`), no calendar | `max(day)` is `'TOTAL'`, and `'01/12/2026' < '02/11/2026'` is true: December sorts before November |
| 3 | A **ratio stored** (CTR, CPA), computed once | 38 of the 203 daily rows have a CTR that disagrees with their own clicks ÷ impressions (clicks were corrected later, the CTR was not), and the TOTAL rows hold an average of daily CTRs |
| 4 | Money as `double precision` (a floating-point number) | cannot store most decimal amounts exactly (0.1 + 0.2 = 0.30000000000000004), so sums drift by tiny bits |
| 5 | A **rule changed silently** inside a column | conversions use a 7-day window until 15 November and a 1-day window after: 12.51 purchases per 100 clicks, then 5.74. The drop starts the day the experiment starts, and someone will blame the experiment |
| 6 | **Mixed grain, no primary key** | daily rows, a TOTAL row per campaign name, and 22 November loaded twice after a crash: `sum(impressions)` gives 329,071 against 161,421 in the event log, more than 2 times |
| 7 | **Ids reused** across kinds: each system numbers from 1 | 4,180 ids belong to two kinds of event at once (click 17 and impression 17) |
| 8 | **Nullable keys without foreign keys** | 342 purchases have no user (one advertiser does not send it), and nothing stops a campaign id that does not exist |
| 9 | The experiment group **copied onto every event** | an old app cache sent the wrong group with some clicks: 151 users appear in both groups |
| 10 | The facts **hidden in JSON** | the cost of every one of the 4,182 clicks is stored as text inside `payload`, and impressions call it `price`: no type, no check, no index, a different name per source |
| 11 | `timestamp` **without a time zone** | servers write UTC, the app writes local time (3 hours behind): all 4,182 clicks appear to happen before their own impression |

**Let a script find the cheap faults.** [`src/orbit/star/review.py`](../../src/orbit/star/review.py) reads the catalog and checks names and types: no primary key, no description, a column that looks like a key (`..._id`, `..._key`) without a foreign key, a nullable key, JSON, a date as text, a time without a zone, money as a floating-point number, a stored ratio. On `modeling_bad` it gives **30 findings**; on our model, **0**. On the shop's star of 'A star schema for the shop' it gives 54: 53 missing descriptions (that star has no data dictionary yet) and one nullable key, `delivered_date_key`, for the orders never delivered, which 'Keys' handles. A script sees names and types only. Faults 5, 6 and 9 are invisible to it, and they are the ones that give wrong numbers: the human review spends its time there.

**Write the comments kindly, and with evidence.** A review is read by the person who built the tables, often under time pressure. A comment that helps has four parts: what works, the risk with a number the author can check, a concrete suggestion, and a question in case you are missing context. Two examples:

> **Fault 6, mixed grain (blocks the dashboard).** Having one row per campaign per day makes the dashboard fast, and that is worth keeping. The TOTAL rows and the reloaded 22 November sit next to the daily rows, though, so `sum(impressions)` gives 329,071 while the event log has 161,421. Could the table keep only daily rows, with a primary key on (campaign_id, day), so that a second load fails instead of doubling the day, and the totals come from a query? Was there a tool that needed the TOTAL rows?

> **Fault 5, a rule changed inside a column (blocks the experiment's readout).** Recording conversions per day is exactly what advertisers ask for. The window behind the column changed from 7 days to 1 day on 16 November, and the conversions per 100 clicks fell from 12.51 to 5.74 that day, the day the experiment started. Could the window become a column (or one column per window), so that a change of setting adds rows instead of changing the meaning of old ones?

Talk about the tables, never about the person ("this column", not "you"). Sort the comments by harm, and say which ones block and which are suggestions. The sheet [`interview/designs/schema-review-checklist.md`](../../interview/designs/schema-review-checklist.md) lists every check of this part, in the order to do them.

### Key terms

| Term | Meaning |
|---|---|
| **Product sense** | Understanding what a product is for, who uses it and how it earns money, well enough to say which numbers show that it works |
| **Metric** | A number computed the same way every time from data, defined by its unit, rule, time window and what is left out |
| **North-star metric** | The one number a whole product steers by, chosen because it captures the value users get, such as weekly engaged users |
| **Input metric** | A smaller number that moves the north star and that one team can act on, such as sessions per active user |
| **Ad load** | Ads per 100 positions viewed in a feed: how much of what people see is ads; a typical guardrail |
| **Conceptual model** | The things a business talks about and how they are linked, in its own words, without columns |
| **Logical model** | Every entity with its attributes, key and links, independent of any database: no types, no indexes |
| **Physical model** | The logical model written for one database: types, NULL rules, constraints, indexes, partitions |
| **Impression** | One ad shown on a screen |
| **CPC / CPM** | Paying per click / per thousand impressions (cost per mille) |
| **CTR, CVR, CPA, ROAS** | Valid clicks ÷ impressions; credited purchases ÷ valid clicks; spend ÷ credited purchases; value of credited purchases ÷ spend |
| **Attribution window** | The longest time between a click and a purchase for the click to get the credit, such as 7 days |
| **Primary metric** | The one number that decides an experiment, written down before it starts |
| **Eligibility** | Who can enter an experiment and when they are assigned: at a moment before the groups see anything different |
| **Assignment** | The record that a unit (a user) is in one group of an experiment, since a moment; one row per experiment and unit |
| **Exposure** | The first moment the groups of an experiment really differ for a user, logged in every group, the control too |
| **Triggered analysis** | Comparing only exposed users of both groups, from their exposure: sharper than all assigned users, and still fair |
| **Lift** | Treatment ÷ control − 1, in percent: how much bigger the treatment's metric is |
| **Sample ratio mismatch** | Groups whose sizes differ from the planned split by more than chance allows: a sign that something decides who gets a row |
| **Data dictionary** | The list of every table and column with its meaning, unit and rules; ours lives in the database as COMMENT ON texts |
| **Reconciliation tolerance** | The difference accepted when a model is compared with its source, written down, such as one cent per campaign-day |
| **Schema review** | Reading someone else's tables before they are used, and saying, with evidence, what will give wrong numbers, break later, or is untidy |

### Common mistakes

- Building tables from what the systems log, and asking the questions afterwards.
- Proposing "engagement" or "conversion" without the unit, rule, window and exclusions: two analysts then compute two numbers.
- Proposing metrics without a guardrail: the ads earn more while people quietly scroll less.
- Storing a CTR, CPA or average next to its parts, computed once: the parts get corrected, the ratio does not (38 of 203 rows here).
- Changing a rule (an attribution window, a fraud filter) inside an existing column instead of adding a column or rows.
- Reading the newest week's conversions as a drop when its window has not closed yet (9.7% against about 12%).
- Writing the assignment row when a user first sees the change, when the change itself decides who sees it: 54.7% instead of 50% in the treatment, and the lift falls from +43.8% to +17.2%.
- Counting events from before the user entered the experiment (+22.3% instead of +43.8%), or comparing exposed treatment users with all control users (+59.7%).
- Copying the experiment group onto every event instead of keeping one assignment row per user: 151 users ended up in both groups.
- Linking by names, storing days as text, money as floating-point numbers, moments without a time zone, facts inside JSON.
- A report table with daily rows, total rows and no primary key: a crash and a rerun double a day without anyone noticing.
- Reconciling only totals: they say that something is off, not where. And reconciling without a written tolerance, so rounding either hides real losses or raises false alarms.
- A review comment without a number, or about the person instead of the table.

### Read more

- Ralph Kimball and Margy Ross, *The Data Warehouse Toolkit* (third edition, Wiley, 2013), chapter 3: the four steps, which start from the business process the business wants to understand; and the Kimball Group's short page [*Four-Step Dimensional Design Process*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/four-4-step-design-process/).
- Ron Kohavi, Diane Tang and Ya Xu, *Trustworthy Online Controlled Experiments: A Practical Guide to A/B Testing* (Cambridge University Press, 2020): metrics in their roles, triggering with counterfactual logging, and sample ratio mismatch.
- PostgreSQL docs, [*COMMENT*](https://www.postgresql.org/docs/current/sql-comment.html) (descriptions on tables and columns) and [*The Information Schema*](https://www.postgresql.org/docs/current/information-schema.html) (the catalog that `orbit.star.review` reads).
- Wikipedia, [*Logical data model*](https://en.wikipedia.org/wiki/Logical_data_model) (with the three levels) and [*Click-through rate*](https://en.wikipedia.org/wiki/Click-through_rate).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The database must be running: `docker compose -f infra/docker-compose.yml ps` should show `orbit-postgres` as `healthy`. Step 1 adds two schemas to the database (a **schema** is a named group of tables, like a drawer): `modeling` (the model built from the questions) and `modeling_bad` (the schema to review). The shop's tables and the star are not touched. **To undo:** step 6 deletes both, with `DROP SCHEMA modeling, modeling_bad CASCADE;`.

The code of this page: the made-up data, the model and the queries in [`sql/136-from-a-business-question-to-a-schema/`](../../sql/136-from-a-business-question-to-a-schema/) (`world.py` makes the data with a fixed seed, `build.py` builds, fills and asks, the `.sql` files hold the model and the questions, `results.md` our output); the schema review and data dictionary in [`src/orbit/star/review.py`](../../src/orbit/star/review.py); the review sheet in [`interview/designs/schema-review-checklist.md`](../../interview/designs/schema-review-checklist.md).

Words again, briefly: an **impression** is an ad shown, a **conversion** a purchase; **CTR** is valid clicks ÷ impressions; an **attribution window** is how long after a click a purchase still credits it; **assignment** puts a user into a group, at **eligibility** (before the groups differ); **exposure** is the first moment the groups differ, logged in both; **lift** is treatment ÷ control − 1; a **data dictionary** lists what every column means; **reconciliation** compares the model with its source.

### 1. Build the model (1 min)

```bash
uv run python sql/136-from-a-business-question-to-a-schema/build.py --keep
```

It makes up four weeks of the feed (186 thousand sessions, 161 thousand impressions, 4,182 clicks, 960 purchases, 9,371 users in the experiment), creates the model from `model.sql`, loads the rows, credits purchases to clicks, checks that every table holds what was made, builds the bad schema, asks every question of the theory and prints each answer as a table. It took 8.3 to 8.4 s on our server (three runs). Every number is a count or a sum of made-up rows from a fixed seed, so yours must equal [`results.md`](../../sql/136-from-a-business-question-to-a-schema/results.md) exactly. `--keep` commits at the end, so the tables stay for the next steps; without it, everything is rolled back.

Scroll up to the table of row counts: 15 tables, among them `dim_date` (28 days) and `fact_feed_session` (185,871 sessions).

### 2. The advertisers' numbers (2 min)

Open psql (PostgreSQL's tool for typing SQL) on the file of the ads questions:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/136-from-a-business-question-to-a-schema/ads_metrics.sql
```

- **`campaign_metrics`:** one row per campaign. Find campaign 8 and check the five ratios of theory part 5 by hand: 687 ÷ 27,013 = 2.54%, 1,374.00 ÷ 136 = 10.10. Look how the query is written: impressions, clicks and credits are each added up per campaign first, then joined, so nothing is counted twice.
- **`attribution_windows`:** 239, 476 and 492 credited purchases of 960, for 1, 7 and 28 days.
- **`conversion_lag`:** week 48 at 9.7%, with `window_still_open` true.

Then open [`attribution.sql`](../../sql/136-from-a-business-question-to-a-schema/attribution.sql): `CROSS JOIN LATERAL` runs the small query once per purchase and window, and `ORDER BY c.clicked_at DESC ... LIMIT 1` keeps the latest click, the as-of join of 'Time, dates and missing days'.

### 3. The experiment, read four ways (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/136-from-a-business-question-to-a-schema/readout.sql
```

Five small tables, in the order of the readout table of theory part 6. Compute two lifts yourself: clicks per user 0.2799 ÷ 0.1947 − 1 = +43.8% in the first table, 0.3109 ÷ 0.2652 − 1 = +17.2% in the third. Then look at the users column: 4,726 and 4,645 in the first, 3,469 and 4,181 in the third. Open `readout.sql` and find the one line that differs between them: where `since` (the moment a user enters) comes from, `a.assigned_at` against the first impression.

### 4. The data dictionary and the reconciliation (2 min)

Print the data dictionary from the database (scroll through it; every table says its grain):

```bash
uv run python -m orbit.star.review --dictionary modeling
```

Then compare the model with the billing:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/136-from-a-business-question-to-a-schema/reconcile.sql
```

The totals differ (161,509 against 161,421 impressions, 12,788.43 against 12,779.37 reais); the second table names the one campaign-day where it happened, campaign 3 on 10 November. Find the tolerance in the last line of the file: `> 0.01`.

### 5. Review the bad schema (2 min)

First the cheap faults, found by the script:

```bash
uv run python -m orbit.star.review modeling_bad
```

30 findings, counted per rule at the end. Run it on `modeling` (0 findings) and, if you built the star of 'A star schema for the shop', on `star` (54 findings, nearly all missing descriptions). Then the evidence for the faults no script sees:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/136-from-a-business-question-to-a-schema/bad_review.sql
```

Now your task. Copy the review sheet (`cp` copies a file) and write, in its part 8, one comment each for faults 9 (the group copied onto every event) and 11 (time without a zone), in the four parts of theory part 8: what works, the risk with its number, a suggestion, a question:

```bash
cp interview/designs/schema-review-checklist.md interview/designs/review-ads-schema.md
```

Model comments are in [Answers: practice](#answers-practice).

### 6. The tests, and clean up (1 min)

```bash
uv run pytest tests/test_modeling_ads_experiments.py tests/test_star_review.py
```

**pytest** runs the tests: 18 pass in about a second. Most need no database: they make a small world of 500 users and check its grains (one row per impression, at most one click per impression, nobody in two groups, exposure never before assignment, billing equal to the log plus the outage), that every table and column of `model.sql` has a description, and that each review rule fires where it should and stays quiet where it should not. Two need the database: they build their tables inside a transaction and roll it back, and they are skipped when the database cannot be reached. Then delete the two schemas:

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA modeling, modeling_bad CASCADE;"
```

### What you built

- A model built from the questions for Orbit's feed, ads and one experiment: 7 dimensions, 7 fact tables each with its grain in its description, and the billing to reconcile with, with every rule the database can enforce: [`model.sql`](../../sql/136-from-a-business-question-to-a-schema/model.sql), filled with made-up data by [`world.py`](../../sql/136-from-a-business-question-to-a-schema/world.py) and [`build.py`](../../sql/136-from-a-business-question-to-a-schema/build.py)
- Real queries for the advertisers' metrics, attribution windows, engagement, the experiment's readout (right and wrong), the reconciliation and the review's evidence: the `.sql` files of the same folder, our output in [`results.md`](../../sql/136-from-a-business-question-to-a-schema/results.md)
- A schema review and data dictionary tool that works on any schema of the database: `uv run python -m orbit.star.review <schema>` ([`src/orbit/star/review.py`](../../src/orbit/star/review.py)), with tests
- A review sheet for any schema, and your first review written on it: [`interview/designs/schema-review-checklist.md`](../../interview/designs/schema-review-checklist.md)

**For the assistant:** `orbit.star.review` is the new module of this page (the line for the list in `src/orbit/star/__init__.py`: "review: checks a schema for common design faults and prints its data dictionary (`python -m orbit.star.review <schema>`)"). It reads only the catalog and needs no tables of its own, so it runs after any build. The star itself is unchanged; its 53 missing descriptions are a good small task for a later page of this phase.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **metric** is a number with an exact definition; the **grain** is what one row stands for; an **impression** is an ad shown; an **attribution window** is how long after a click a purchase still credits it; **assignment** puts a user into a group, **exposure** is the first moment the groups differ; **lift** is treatment ÷ control − 1; **reconciliation** compares a model with its source.

**1.** Ravi asked for tables for the new ads. Where did the page start?

- A. With the tables the ad server already logs, copied as they are
- B. With the goal of the people who will read the numbers, then their questions, then metrics with exact definitions, then the business processes, then the grain and the tables
- C. With the fastest database for clicks
- D. With the physical model: types and indexes first, meaning later

**Your answer:**

**2.** Which describes a **north-star metric**, such as weekly engaged users?

- A. Any metric that went up last week
- B. A number that must not get worse while another one improves, such as ad load
- C. The one number the whole product steers by, chosen because it captures the value users get; input metrics such as sessions per active user move it
- D. The metric with the most decimals

**Your answer:**

**3.** At which level of a model do column types, NOT NULL, CHECK rules and indexes appear first?

- A. The conceptual model
- B. The logical model
- C. The business process
- D. The physical model

**Your answer:**

**4.** `fact_ad_click` has `impression_id ... NOT NULL UNIQUE`. What does that say about the grain?

- A. Every impression gets a click
- B. Every click belongs to exactly one impression, and an impression has at most one click (a double tap is one click)
- C. A click can belong to several impressions
- D. Clicks without impressions are allowed

**Your answer:**

**5.** With a window of 1, 7 and 28 days, 239, 476 and 492 of the 960 purchases got a click's credit. Why do longer windows credit more, and why never all 960?

- A. Longer windows count each purchase several times
- B. The 28-day window includes purchases from before the data started
- C. The credit table has a bug for short windows
- D. A longer window reaches clicks further back before the purchase; about half of the purchases had no valid click on that advertiser's ads at all, so no window credits them

**Your answer:**

**6.** Purchases within 7 days per click were 13.4%, 12.3% and 11.9% for weeks 45 to 47, and 9.7% for week 48. What is the most likely reason for week 48?

- A. The 7-day window of its latest clicks has not closed when the data stops, so some of their purchases are still to come
- B. The ads of week 48 were worse
- C. The experiment lowered conversions
- D. Week 48 had fewer clicks

**Your answer:**

**7.** Read as if users were assigned when they first saw an ad, the experiment had 3,469 control and 4,181 treatment users (54.7%), and a clicks lift of +17.2% instead of +43.8%. Why?

- A. The random split is broken: the hash puts more users into the treatment
- B. Users in the treatment click less
- C. The treatment shows its first ad at position 3, the control at 6, so the change decides who gets a row: the control keeps only keener scrollers, and the groups are no longer alike
- D. The control group lost users to an outage

**Your answer:**

**8.** Counting each assigned user's clicks over all four weeks gave a lift of +22.3%, against +43.8% after assignment. Why lower?

- A. Two of the four weeks came before the experiment, when both groups saw the same feed: the difference stays, the base doubles, and the lift is diluted
- B. More users were counted in the four weeks
- C. The four weeks include the outage
- D. Clicks of the first two weeks were invalid

**Your answer:**

**9.** In `campaign_report`, `sum(impressions)` gives 329,071; the event log has 161,421. What fix does the review propose?

- A. Divide every sum by two in the dashboard
- B. Delete the event log, which must be missing rows
- C. Store the CTR instead of impressions
- D. Keep one grain (daily rows only) with a primary key on (campaign_id, day), so a reload fails instead of doubling a day, and compute totals in a query

**Your answer:**

**10.** The billing has 161,509 impressions, the model 161,421. What does comparing them at the grain of one campaign on one day add to comparing the totals?

- A. Nothing: the totals already show the difference
- B. It makes the difference disappear
- C. It says where the difference is (campaign 3 on 10 November: 707 billed, 619 logged), and with a written tolerance it separates a real loss from rounding of a few cents
- D. It is faster than comparing totals

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Metric:** a number with an exact definition: unit, rule, time window, what is left out. A **north-star metric** is the one the product steers by; a **guardrail** must not get worse.
- **Grain:** what one row of a table stands for; a **fact table** holds events, a **dimension table** their descriptions.
- **A/B test:** users split at random into a control and a treatment group; **assignment** says who is in which group since when, **exposure** when the groups first differ for a user.

### Data engineering

**1. The product team wants to measure engagement. Which metrics do you propose, and which tables do they need?**

*Start from the goal, then a north star, its inputs and a guardrail, each with an exact definition; then the process behind each metric and the fact table with its grain.*

**2. Design the tables for reading A/B tests.**

*Think of what is written before the start, one row per experiment and user, eligibility against exposure, exposure in both groups, and only events after entry.*

**3. Model impressions, clicks and conversions for an ad platform.**

*Think of four grains, where the money lives, invalid clicks, the attribution window as a column, and windows that have not closed.*

**4. Here is a schema. Review it.**

*Think of starting from the questions, the cheap checks a script can do, the faults that give wrong numbers, evidence for each comment, and how to say it kindly.*

**5. What is a data dictionary, and how do you keep it true?**

*Think of where it lives, who updates it and when, and how a test notices a column without a description.*

**6. How do you check that a model agrees with its source?**

*Think of the shared grain, totals against rows, a full join, a written tolerance, and what happens when the check fails.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 76 | From product sense to metrics to a schema: walk through it for a product. | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 3](#1-start-from-the-question-not-from-the-data) |
| DE 107 | Model the data of A/B experiments. | [Interview question 2](#answers-interview-questions), [Theory, part 6](#6-case-two-an-experiment-and-the-tables-its-readout-needs) and [Practice, step 3](#3-the-experiment-read-four-ways-2-min) |
| DE 118 | Model impressions, clicks and conversions. | [Interview question 3](#answers-interview-questions), [Theory, parts 4 and 5](#5-case-one-advertising) and [Practice, step 2](#2-the-advertisers-numbers-2-min) |
| DE 123 | What is a data dictionary? | [Interview question 5](#answers-interview-questions), [Theory, part 7](#7-a-data-dictionary-and-a-reconciliation) and [Practice, step 4](#4-the-data-dictionary-and-the-reconciliation-2-min) |
| DE 124 | Review a badly designed schema. | [Interview question 4](#answers-interview-questions), [Theory, part 8](#8-reviewing-a-schema), [Practice, step 5](#5-review-the-bad-schema-2-min) and [Answers: practice](#answers-practice) |
| DE 125 | How do you reconcile a model with its source? | [Interview question 6](#answers-interview-questions), [Theory, part 7](#7-a-data-dictionary-and-a-reconciliation) and [Practice, step 4](#4-the-data-dictionary-and-the-reconciliation-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 136 | [From a business question to a schema](phase-12-data-modeling/136-from-a-business-question-to-a-schema.md) | Build | 6/10 | 9/10 | 2027-05-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 1 and 3 (put the next free number in the first column):

```
| N | 136 · From a business question to a schema | Experiment ads_earlier on made-up data (9,371 users assigned): lift of valid ad clicks per user, assigned at eligibility, events after assignment | +43.8% (guardrail: positions viewed per user −5.3%) | read as if assigned at the first ad seen: +17.2%, treatment share 54.7%; all four weeks counted: +22.3% | `uv run python sql/136-from-a-business-question-to-a-schema/build.py`, readout.sql |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your review sheet goes in too. `git status` first: nothing under `data/` and no `.env` may be in the list (they are in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 136: From a business question to a schema"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Grain, facts and dimensions', theory part 1. First the activity that creates the data (selling items), then what one row means (one order item), then the descriptions (product, customer, day), then the numbers (price, freight). This page puts the questions and metrics in front of the first step: they say which processes matter.
*Why not the others:* B, C and D: every column must be true at the grain, so dimensions and facts cannot come before it, and the grain belongs to a process, so the process comes first.

**2. C.** Taught in 'Grain, facts and dimensions', theory part 5. An average is non-additive: averaging the categories' averages gave 146.32 instead of 120.65. With the sum and the count stored, any group's average is Σ sums ÷ Σ counts. This page meets the same rule in a review: a stored CTR next to its clicks and impressions.
*Why not the others:* A: an average of averages weighs a category of 203 items like one of 11,115. B: medians cannot be combined at all. D: extremes say nothing about the average.

**3. D.** Taught in 'A star schema for the shop', theory part 5. Everything else about an order went into other dimensions, so only its number is left, and it stays on the fact row: `count(DISTINCT order_id)` counts orders. Receipt and ticket numbers are the usual examples.
*Why not the others:* A: a junk dimension is a small table of combinations of flags (49 rows of status and payment). B: role-playing is one dimension used in several roles. C: snowflaking splits a dimension into a chain of tables.

**4. B.** Taught in 'A star schema for the shop', theory part 4. One calendar plays three roles (bought, promised, delivered), through three keys. This page's model has one date key per fact table, and each experiment has its own moments of entry and exposure.
*Why not the others:* A and C: those are other kinds of dimension. D: there is one `dim_date` with 1,096 rows; three keys point to it.

**5. B.** Taught in 'A star schema for the shop', theory part 7. The whole build is one transaction: a difference raises an error before the commit, nothing of the new build is saved, and readers keep seeing the old star. This page reconciles the ads model with the billing the same way, at the grain of one campaign on one day.
*Why not the others:* A: a model that disagrees with its source must not reach the reports. C: the source is never changed by the model's checks. D: running again on the same data gives the same difference.

**6. A.** Taught in 'Product metrics: active users, retention, churn', theory part 3. Stickiness is the average daily users divided by the month's users: the share of this month's users who come on a typical day. It is a ratio, so look at its top and bottom too. This page's north star, weekly engaged users, asks a similar question per week: who came on 3 or more days?
*Why not the others:* B: that would be retention into the next month. C: that is a conversion. D: growth compares months; stickiness stays inside one.

**7. C.** Taught in 'Funnels and pivots', theory part 1. "Who paid?" per visitor over four months is 14.48%; per visitor-day it is 4.93%. Both are true; they answer different questions. This page asks the same of every metric: its unit comes first, in the definition.
*Why not the others:* A: colors come last. B: finding the drop-off is what the funnel is for, after it is defined. D: the order matters, but the unit decides the numbers.

**8. C.** Taught in 'Time, dates and missing days', theory part 6. Last touch gives the credit to the visit that ended in the sale: search. First touch would give it to social media. This page adds a window: the credited click must be at most N days before the purchase.
*Why not the others:* A: that is first touch. B: splitting the credit is another kind of rule, not last touch. D: direct was not one of this buyer's channels.

**9. D.** Taught in 'From a business goal to an ML task', theory part 5. A proxy stands in for the business metric because it is easier or faster, but it can improve alone. This page's input metrics play a similar role for the north star, which is why each one comes with a guardrail.
*Why not the others:* A: measuring the same number twice is not a proxy. B: that is a guardrail metric. C: that is the baseline.

**10. D.** Taught in 'The threshold is a business decision'. With a caught late order at R$ 20, a missed one at R$ 80 and a false alarm at R$ 5, a call pays for itself when at least 1 called order in 13 is really late (a break-even of 0.0769); accuracy cannot see that. The lesson of this page is the same: a metric comes from what the business cares about, not from what is easy to compute.
*Why not the others:* A: accuracy is computed after a threshold turns probabilities into answers. B: ease is not the reason. C: accuracy picks whatever threshold gives the most right answers, which is not 0.5 in general.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** Goal (advertisers: know what their money bought), questions (what did a purchase cost me per campaign?), metrics with definitions (CTR, CPA, with valid clicks and a 7-day window), processes (showing, clicking, buying, crediting), and only then fact tables with their grains. Like planning a kitchen from what you will cook.
*Why not the others:* A: that is how the untrusted report table was born. C: the database comes long after the questions. D: the physical model is the last level, written from the logical one.

**2. C.** A north star captures the value users get and moves slowly enough to steer by; input metrics (active users, sessions per user, positions per session) move it and can be acted on by one team. Weekly engaged users was 4,845 of 8,525 active users in week 45.
*Why not the others:* A: a metric is chosen for its meaning, not for its last move. B: that is a guardrail. D: decimals are not meaning.

**3. D.** The physical model writes the logical one for a database: `bigint`, `numeric(12, 6)`, `timestamptz`, NOT NULL, CHECK, UNIQUE, foreign keys, indexes, later partitions.
*Why not the others:* A: the conceptual model has boxes and verbs, no columns. B: the logical model has attributes, keys and links, but no types or indexes. C: a business process is an activity, not a level of a model.

**4. B.** `NOT NULL` with a foreign key: every click belongs to an impression. `UNIQUE`: no impression has two clicks, so a double tap is stored once. The grain "one row per click, at most one per impression" became a rule the database enforces.
*Why not the others:* A: 161,421 impressions got 4,182 clicks; most get none. C and D: the constraints forbid exactly that.

**5. D.** The window is how far back before a purchase a click may be: 1 day finds only quick buyers, 28 days finds more. But about half of the 960 purchases were made by people who never clicked an ad of that advertiser (the made-up data adds such buyers on purpose, as real life has them), so no window credits them.
*Why not the others:* A: the primary key (purchase, rule, window) allows one credit per purchase and window. B: the data starts on 2 November; nothing comes from before. C: the shorter windows are right; they are a stricter rule.

**6. A.** A click on 28 November has had only one or two days to bring a purchase when the data stops on 29 November. Its 7-day window is still open, so week 48 looks worse than it is. The query marks such weeks (`window_still_open`).
*Why not the others:* B: nothing in the data says the ads got worse. C: the experiment changes impressions, not what happens after a click. D: week 48 had 1,098 clicks, more than weeks 45 and 46; the rate, not the count, fell.

**7. C.** A row is written only when a user sees an ad, and the change moves the ad from 6 to 3, so the change decides who enters: light scrollers enter the treatment but not the control. The groups differ before the comparison starts (54.7% instead of 50%, a sample ratio mismatch), and every metric is biased: clicks +17.2% instead of +43.8%, positions viewed −16.8% instead of −5.3%.
*Why not the others:* A: assigned at eligibility with the same hash, the split is 49.6%: the hash is fine. B: the treatment clicks more in every readout. D: the outage was on 10 November, before the experiment.

**8. A.** Both groups had the same feed in weeks 45 and 46, so those clicks add the same amount to both: the difference between the groups stays about the same, while the base it is divided by grows, and the lift falls to +22.3%. Only events after a user's entry belong to an experiment.
*Why not the others:* B: the same 9,371 users are counted. C: the outage removed 2 valid clicks of one campaign, before the experiment; it cannot halve a lift. D: invalid clicks are left out in all readouts.

**9. D.** The table mixes three things: daily rows, a TOTAL row per campaign name, and a day loaded twice. One grain with a primary key makes the reload fail instead of doubling a day; totals come from `sum()` on the daily rows. The comment starts by keeping what works (one row per campaign per day is fast to read).
*Why not the others:* A: dividing by two hides the fault and is wrong as soon as anything changes (the duplicated day already makes it 2.04, not 2). B: the event log agrees with the billing, apart from the outage. C: a stored CTR is another fault of the same table.

**10. C.** Totals say that 88 impressions, 2 clicks and 9.06 reais are missing, not where. At the billing's grain, one row stands out: campaign 3 on 10 November, the outage. The tolerance (one cent per campaign-day) leaves out the 0.06 reais of rounding spread over the month, so the check raises one real alarm and no false ones.
*Why not the others:* A: totals cannot say which campaign or day. B: the difference is real; the grain locates it. D: it is a little more work, done because it answers "where?".

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. The product team wants to measure engagement. Which metrics do you propose, and which tables do they need?

- **Ask first:** which product, which users, and what decision the metric will drive (a launch, a team's goal, a dashboard for the board). Then state the **goal** in one sentence: "people get value from the feed often, and come back".
- **North star:** **weekly engaged users**, users active on 3 or more distinct days of an ISO week. It reflects value (habit), not only usage, and it moves slowly enough to trust. In our made-up feed: 4,845 of 8,525 weekly actives in week 45.
- **Input metrics** (what teams can move): weekly or daily active users, sessions per active user (5.46), depth per session such as positions viewed (7.16) or time spent, day-7 retention of new users, creation and interaction rates (posts, likes, shares) if the feed has them.
- **Guardrails:** ad load (11.12 ads per 100 positions), crash rate and load time, hides and reports per user, notifications turned off. Each one catches a way to raise engagement that hurts users.
- **Definitions:** for each metric the unit, rule, window, clock and exclusions (robots, employees). Store the parts of ratios, never the ratios.
- **Tables:** `fact_feed_session` (one row per session: user, start, positions or seconds; the source of actives, sessions, depth and retention), `fact_feed_event` if interactions matter (one row per like, share, hide), `fact_ad_impression` for ad load; dimensions `dim_user` (signup date for cohorts, platform), `dim_date` (ISO week, weekday), `dim_content` if needed. Weekly engaged users is a `count(DISTINCT date_key) >= 3` per user and week on the session table.
- **Close the loop:** say what decision each metric changes, and how it would be tested (an A/B test with the north star or an input as the primary metric and the guardrails beside it).

#### 2. Design the tables for reading A/B tests.

- **Experiment definition**, written before the start: `dim_experiment` (id, hypothesis, **unit of randomization** such as user, eligibility rule, exposure point, start, end, **primary metric**, guardrails), `dim_variant` (experiment, variant, planned share).
- **Assignment:** `fact_assignment`, one row per experiment and unit, primary key on both, with variant and `assigned_at`. Assign at **eligibility**, a point before the variants differ (here the first feed session of the experiment), with a deterministic hash of experiment and user, so the same user always lands in the same group. Never store the variant on every event: a cache bug put 151 users in both groups in our bad schema.
- **Exposure:** `fact_exposure`, the first moment the variants differ for a unit, logged in **all** groups, control included (**counterfactual logging**). It enables a **triggered analysis**: exposed against exposed, sharper and still fair.
- **Events:** the ordinary fact tables (sessions, impressions, clicks, purchases). The readout joins them to assignment by user and time: only events in [entry, end).
- **Metric layer:** per-unit aggregates (one row per experiment, unit, metric), from which the readout computes means, lifts and their uncertainty.
- **Traps to name, with our numbers:** assigning when the change is seen (54.7% instead of 50%, lift +17.2% instead of +43.8%); counting pre-assignment events (+22.3%); exposed treatment against all control (+59.7%). Check the **sample ratio** of every readout against the plan.

#### 3. Model impressions, clicks and conversions for an ad platform.

- **Questions first:** advertisers want spend, CTR, CPC, CPA and ROAS per campaign and day; Orbit wants revenue and ad load; finance wants billing to match.
- **Grains:** `fact_ad_impression` (one row per ad shown: user, ad, placement, position, time, cost for CPM), `fact_ad_click` (one row per click, foreign key and UNIQUE on `impression_id`, `is_valid` from the fraud filter, cost for valid CPC clicks), `fact_conversion` (one row per purchase as the advertiser reports it, with no ad columns), `fact_conversion_credit` (one row per purchase, attribution rule and window, pointing to the credited click). Dimensions: advertiser, campaign (billing type, bid, dates), ad, user, date.
- **Money lives on the charged event**; spend is the sum over impressions plus clicks, each aggregated at its own grain before joining.
- **Attribution window as data:** last click within 1, 7, 28 days gave 239, 476 and 492 of 960 purchases in our data, so the window is a column, never a silent setting. Mark windows that have not closed (week 48 at 9.7% against about 12%).
- **At scale:** impressions are billions a day, so partition by day, keep raw logs, and aggregate to daily per-campaign rollups for dashboards (keeping counts and sums, not ratios); deduplicate clicks by impression id.
- **Reconcile** daily with billing at campaign and day; our check found a 3-hour logging outage on one campaign-day.

#### 4. Here is a schema. Review it.

- **Start from the questions** the schema must answer; try to write the key queries on it. A question it cannot answer is the first comment.
- **Cheap checks** (a script can do them, ours finds 30 on the bad schema and 0 on the good one): primary keys, declared and NOT NULL foreign keys, types (dates as `date`, moments as `timestamptz`, money as `numeric`), no facts hidden in JSON, no stored ratios, descriptions.
- **Expensive checks** (only a person sees them): one grain per table (our report mixed daily rows, TOTAL rows and a reloaded day: 329,071 against 161,421), ids reused across kinds (4,180), rules changed silently inside a column (7-day window, then 1-day: 12.51 then 5.74 conversions per 100 clicks), experiment groups copied onto events (151 users in both groups), times on two clocks (every click before its impression).
- **Evidence for each comment:** a number or a query the author can run.
- **Tone:** what works, the risk with its number, a suggestion, a question; about the tables, never the person; sorted by harm, with blocking and non-blocking marked.

#### 5. What is a data dictionary, and how do you keep it true?

- **What:** every table and column with its meaning, unit, allowed values, rules (which window, valid clicks only), owner, and each table's grain. It is what a new colleague, an analyst or a text-to-SQL assistant reads before writing a query.
- **Where:** next to the data, not in a separate wiki: in PostgreSQL with `COMMENT ON TABLE/COLUMN`, in dbt as descriptions in the model's YAML file, in a catalog tool that reads them. Ours is printed from the catalog by `orbit.star.review --dictionary`.
- **Keeping it true:** the change that adds or changes a column also changes its description (code review checks it); a test or the review script fails on a column without a description; the rule of a column never changes silently (add a column instead).
- **Example:** our shop's star has 53 columns and tables without a description: the script lists them, which turns "document the star" into a small, checkable task.

#### 6. How do you check that a model agrees with its source?

- **Choose the source of truth** for each number (billing for money, the shop's tables for orders) and the **grain both share** (campaign and day; order).
- **Compare counts and sums** at that grain with a FULL JOIN, so rows on only one side show up. Totals say that something is off; the grain says where. Our model was 88 impressions and 9.06 reais short in total; the grain showed one campaign-day (a logging outage).
- **Write the tolerance:** none for counts, one cent per row for money here, so the 0.06 reais of rounding pass and the outage does not.
- **Also check structure:** no duplicates of the key, no orphans (foreign keys), no rows outside the expected dates.
- **Act on failure:** run the check in the load, inside the transaction, and refuse to commit on a difference above tolerance (as the shop's star build does), or alert and quarantine the day. Deeper reconciliation patterns come back in 'Duplicates and reconciliation'.

### Answers: practice

Model comments for the two faults of practice step 5, in the four parts of theory part 8. Yours may differ and still be good: check that each has the number, a suggestion and no word about the person.

> **Fault 9, the experiment group copied onto every event (blocks every experiment readout).** Having the group on the event makes a quick count per group easy, and that need is real. Because the app sends the group with each event, an old cache can send a different one: 151 users carry both groups in `events`, so they are counted in both, and nobody can say which group they were in. Could the assignment live in its own table, one row per experiment and user with a primary key on both and the moment of assignment, and the readout join events to it? Was the group added to events for a tool that cannot join?

> **Fault 11, `created` without a time zone (wrong order of events).** Keeping the moment of every event is exactly right. The servers write UTC and the app writes local time, 3 hours behind, into the same column, so all 4,182 clicks appear to happen before their own impression, and any "time from impression to click" is negative. Could the column become `timestamptz`, with each source sending its offset (or converting to UTC before it writes)? Do we know which other sources write local time?

<!-- nav:start -->
**Previous:** [135 · Many-to-many and hierarchies](135-many-to-many-and-hierarchies.md) · **Next:** [137 · Drill: model five businesses](137-drill-model-five-businesses.md) · [Phase 12: Tables built for questions](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 27 iterations)
<!-- nav:end -->
