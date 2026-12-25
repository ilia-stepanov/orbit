# 023 · From a business goal to an ML task

`ML` · `Review` · [Phase 02: One model, end to end](README.md) · 30 minutes

**Goal:** take a wish that no model can learn, Noor's "fewer angry customers", and turn it into a task a model can learn: an action that someone will take, a prediction for each order, a label, and the numbers that show whether it worked. Measure on the shop's own reviews how much of the anger comes with late deliveries (62.47% of late orders got 1 or 2 stars, against 9.31% of the orders on time). Then learn the seven steps that every design answer follows, and fill in the first page of your own design.

**You will learn:** what **problem framing** is (turning a business goal into a prediction task); how to measure a goal before you try to move it; the difference between a **business metric**, a **proxy metric**, an **offline metric** and an **online metric**, and why a model can win offline and lose online; why a link in the data (correlation) does not prove that changing one thing changes the other (causation); how to turn a model's effect into the number the company cares about; and the seven steps of a design answer: requirements, metrics, data, features, model, serving, monitoring.

**Words you need first:**

- **Label, prediction, baseline, accuracy:** from 'The first prediction'. The **label** is the right answer of an example (for the late-delivery model, late = 1 or on time = 0); a **prediction** is a model's answer before the right answer is known; the **baseline** is the simplest sensible prediction ("every order arrives on time"); **accuracy** is right predictions divided by all predictions.
- **Late:** the label of 'The first prediction': an order is late when it arrived on a later *day* than the day the shop promised. Of the 96,470 delivered orders with a delivery date, 6,534 (6.77%) were late.
- **Review:** after an order, the shop asks the buyer for a score of 1 to 5 stars and an optional comment. The table `order_reviews` holds them.
- **Query, SQL, psql:** a **query** is a question to the database, written in **SQL** (the language of databases); **psql** is PostgreSQL's tool for typing SQL.
- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.

> **From Noor, chief executive:** My goal for next year is simple: fewer angry customers. Every one-star review is a buyer who may never come back. Everybody tells me "machine learning" can help, but I cannot hand a computer the sentence "make customers happier". Tell me what exactly a model would predict, what we would do with that prediction, and which number on my dashboard should move if it works.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read how a goal becomes a task, the four kinds of metric and the seven steps | 5 min |
| [Practice](#practice) | Measure the anger in the shop, then fill in your first design page | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the late-delivery label and the baseline ('The first prediction') and about the reviews in the shop's database (joins, NULL, the data itself), which this page measures. A few come from further back: how the prompts were scored ('Prompting techniques') and the questions to ask before writing code ('Drill: count things with Python'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 023` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **label** is the right answer of an example; a **baseline** is the simplest sensible prediction; **accuracy** is right predictions divided by all predictions; **NULL** is the database's mark for "no value here"; a **join** puts the rows of two tables side by side where a column matches.

**1.** *(review: 'The first prediction')* A colleague says: "My late-delivery model is right 92% of the time on our delivered orders." What do you answer first?

- A. That is below the 93.23% that "every order arrives on time" already scores without looking at any order, so as it stands it is worse than doing nothing; how many of the 6,534 late orders does it catch?
- B. 92% is an excellent score: ship it
- C. 92% means it catches 92% of the late orders
- D. Accuracy cannot be computed for late deliveries

**Your answer:**

**2.** *(review: 'The first prediction')* The late-delivery model will make its prediction at the moment of the purchase. Which information may it use as input?

- A. The delivery date, because it is the most precise information about lateness
- B. Every column of the table `orders`, since they are all in the same row
- C. Only what is already known at the purchase (for example the promised date, the seller, the weight of the parcel); never the delivery date, which is used to make the label and does not exist yet at that moment
- D. Only the label itself

**Your answer:**

**3.** *(review: 'The first prediction')* That page listed three kinds of baseline: the most common answer, a random guess, and a simple rule. Which of these is a *simple rule*?

- A. "Every order arrives on time"
- B. "Late if the promise is less than a week away"
- C. "Late" for 6.77% of the orders, picked at random
- D. A model trained on thousands of past orders

**Your answer:**

**4.** *(review: 'Joins and their traps')* The table `order_reviews` has one row per review, and 547 orders have two or three reviews. You want the share of orders with a bad review, so you join `orders` with `order_reviews` on `order_id` and count rows. What goes wrong, and what fixes it?

- A. Nothing: every order has exactly one review
- B. The join drops every order that has two reviews
- C. The database refuses to join two tables that both have a column `order_id`
- D. An order with two reviews becomes two rows (fan-out), so it is counted twice; first squeeze the reviews into one row per order (for example its worst score, with `GROUP BY order_id`), then join

**Your answer:**

**5.** *(review: 'NULL: the value that is not there')* 646 delivered orders have no review, so after a LEFT JOIN (a join that keeps every order, with NULL where no review matched) their `review_score` is NULL. Someone writes `COALESCE(review_score, 5)` to "fill in the holes" before computing the share of happy customers. (`COALESCE(a, b)` gives `a`, or `b` when `a` is NULL.) What is wrong with that?

- A. Nothing: a customer who writes no review must be happy
- B. COALESCE does not work on whole numbers
- C. The query becomes slower but gives the same share
- D. It invents an answer: buyers who never wrote a review are counted as fully happy, although nobody knows how they felt; a hole should stay "unknown" unless it really means a value

**Your answer:**

**6.** *(review: 'Drill: count things with Python')* Before writing code for "the ten most frequent addresses in a log", a good candidate asks a few short questions: count which lines? what about equal counts? how big is the file? Why ask before writing code?

- A. To use up the time, so the interviewer asks fewer questions
- B. Each answer changes the code: which lines count, how ties are ordered, whether the file fits into memory
- C. Because the interviewer will not accept code without questions
- D. To find out which programming language to use

**Your answer:**

**7.** *(review: 'Meet the data: load the shop into Postgres')* Where do the orders of Orbit's shop come from?

- A. They are real orders of a Brazilian online marketplace (Olist) from 2016 to 2018, made anonymous and published as a public dataset
- B. A script made them up, with random numbers
- C. They arrive live from Orbit's own website every day
- D. They are a sample of orders from a large American shop

**Your answer:**

**8.** *(review: 'The first prediction')* With the page's definition (late = delivered on a later day than the promised day), how many of the 96,470 delivered orders with a delivery date were late?

- A. 440
- B. 1,292
- C. 6,534
- D. 7,826

**Your answer:**

**9.** *(review: 'Prompting techniques')* The few-shot prompts (prompts that show the model a few solved examples before the real question) showed three solved examples. Why must those examples never be taken from the 20 questions of the exam?

- A. The model would get free right answers on the questions it was shown, and the score would say more than the prompt really does (this is called leakage)
- B. The exam questions are too long to fit into a prompt
- C. The model refuses questions it has seen before
- D. Examples from the exam always make the score worse

**Your answer:**

**10.** *(review: 'Prompting techniques')* Every prompt was scored on two things, "right" and "format", plus the tokens (the pieces of text a model reads and writes) and seconds it took. Why not only on the share of right decisions?

- A. Because the share of right decisions cannot be computed for a language model
- B. A decision that is right but not in the exact shape a program expects cannot be used, and a prompt that gets three more right while taking 26 times longer may not be worth it: one number can hide what the product needs
- C. Because the format score is always the same as the right score
- D. Because the seconds decide alone which prompt wins

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How a wish becomes a task, which numbers tell whether it worked, and the seven steps that every design answer follows. Every new word is explained the first time it appears.

### 1. A goal is not a task

Noor wants "fewer angry customers". A model cannot learn that. A model, as 'The first prediction' showed, learns one thing: from many **examples** whose answers are known (past orders, each with its label), it finds a rule that gives the answer for a new example. "Fewer angry customers" is not an answer about one example. It is a wish about the whole company.

Turning such a wish into something a model can learn is called **problem framing**. An everyday picture: "I want to get fitter" is a wish. "Walk 8,000 steps a day, counted by my phone, and check every Sunday whether my resting pulse went down" is a plan you can follow and check. The wish did not change; it got an action, a thing to count, and a way to see whether it works.

A framing answers five questions, in this order:

1. **What decision or action will change?** Somebody must do something differently because of the prediction. If nobody acts on it, a model is worthless, however good its score.
2. **What exactly is predicted, for which example, and when?** "For each new order, at the moment of the purchase, predict whether it will arrive late." The moment matters: the model may only use what is known then.
3. **What is the label?** The right answer, which must be computable for past examples. For lateness, 'The first prediction' already wrote it down: delivered on a later day than promised.
4. **Which numbers show whether it worked?** One for the company, one for the model on past data, one for the real world after the launch (parts 5 and 6).
5. **Is machine learning needed at all?** What does the simplest rule, or what the business does today, already achieve? A model must beat that.

Before you choose the action, measure the goal itself. That comes first.

### 2. Measure the goal before you move it

What is an "angry customer"? Noor did not say, and a number cannot exist without a definition. The shop's reviews give a natural one:

- **An order is angry when its review gave 1 or 2 stars** out of 5. Three stars is lukewarm, four and five are happy.
- **An order with several reviews counts once, with its worst score.** 547 orders have two or three reviews ('Joins and their traps'); joining them directly would count those orders twice (**fan-out**: a row that meets several partners in a join appears once for each). So the reviews are first squeezed into one row per order.
- **An order without a review is unknown, not happy.** 768 orders have no review. They stay out of the share, rather than being filled in as "happy" ('NULL: the value that is not there').
- **We count orders, not people.** A customer who bought twice counts twice. That is close enough for Noor's question, and the definition says so out loud.

This gives Noor's goal a number, the **business metric**: the number that the company itself cares about and puts on its dashboard.

```
angry share = angry orders ÷ reviewed orders
```

Read it out loud: "the angry share is the number of angry orders divided by the number of orders that have a review". On the whole shop (the query is in the practice):

```
angry share = 14,533 ÷ 98,673 = 0.1473, or 14.73%
```

About one reviewed order in seven ends with one or two stars. "Fewer angry customers" now means: **bring 14.73% down**. Every later number on this page is judged against that one.

### 3. Where does the anger come from?

Now split the orders into three groups and compute the angry share in each. We ran this on the shop's database:

| Orders | Reviewed | Angry (1 or 2 stars) | Angry share |
|---|---|---|---|
| delivered on time | 89,443 | 8,324 | **9.31%** |
| delivered late | 6,381 | 3,986 | **62.47%** |
| not delivered (canceled, still on the way ...) | 2,849 | 2,223 | 78.03% |
| **the whole shop** | **98,673** | **14,533** | **14.73%** |

Read the middle row: of the late orders with a review, 3,986 ÷ 6,381 = 62.47% gave one or two stars. Of the orders on time, 9.31%. A late order ends angry about **6.7 times as often** (62.47 ÷ 9.31 = 6.71). And the more days late, the angrier:

| Delivered | Reviewed | Angry share |
|---|---|---|
| 8 or more days early | 70,929 | 9.0% |
| 0 to 7 days early (0 = on the promised day) | 18,514 | 10.4% |
| 1 day late | 820 | 19.8% |
| 2 to 3 days late | 1,032 | 42.1% |
| 4 to 7 days late | 1,748 | 67.7% |
| 8 or more days late | 2,781 | 79.4% |

**Read the first table the other way round too.** Of the 14,533 angry orders, how many were late?

```
3,986 ÷ 14,533 = 0.274, or 27.4%
```

Only about a quarter. 8,324 angry orders (57.3%) arrived on time: the product was poor, it was not what the photo showed, the seller was rude. 2,223 (15.3%) never arrived. So late deliveries are a **strong** lever (a late order is very likely to be angry) but a **limited** one (most angry orders are not late). Even a perfect answer to lateness leaves about three angry orders in four untouched. Say this to Noor before anyone promises her the moon.

**A link is not a cause.** Two numbers that rise and fall together are **correlated**. That one *causes* the other (**causation**) is a stronger claim. An everyday example: in summer, people buy more ice cream and get more sunburns, but ice cream does not burn skin; the sun drives both. Here, the anger that climbs with every day of delay makes a cause very likely. But our plan is not "make parcels faster"; it is "warn the customer". Whether a *warning* makes a late customer less angry is a different question, and these tables cannot answer it. Only a test with real customers can (part 5).

### 4. Choose the action, then the prediction

The same goal allows several framings. Three for Noor:

| Framing | The prediction | The action | The catch |
|---|---|---|---|
| **A. Warn early** | at the purchase: will this order arrive late? | Leo's team warns the customer before the promised day passes, perhaps with a small gift | warnings to orders that arrive on time annoy people |
| **B. Honest promises** | at the purchase: how many days will delivery take? | show a shorter promise that the shop can keep | a shorter promise makes more orders "late" |
| **C. Catch the anger** | will this customer give 1 or 2 stars? | ... nobody knows what to do with that | the review arrives after the harm, and it has many causes |

Framing B deserves a look, because of two numbers from our data: the shop promised a median of **24 days**, and the parcels arrived after a median of **10.2 days** (the **median** is the middle value when all values are sorted). 70,929 of the delivered orders with a review arrived 8 or more days early. The promises are padded, which keeps lateness rare (6.77%), but a promise of 24 days may scare buyers away before they buy. That is a question for Priya, who runs the shop, and a good "trade-off" to mention in an interview.

Framing C is the trap. It predicts the goal itself, which sounds direct, but the label (the review) comes about 13 days after the purchase, after the harm is done, and 57% of angry orders come from causes that a warning about delivery cannot touch. "This customer will be angry" gives nobody anything to do.

**We choose framing A.** It has an action (Leo's warning, from his ticket in 'The first prediction'), a moment (the purchase), a label that is known for every past delivered order, and the baseline is already measured: "every order arrives on time" is right 93.23% of the time and catches none of the 6,534 late orders. The task is a **classification** into two classes (late or on time), which is what this phase trains in 'The first model, end to end'.

### 5. Four kinds of numbers: business, proxy, offline, online

A model is judged with several numbers at once. They form a ladder, from the one the company cares about to the one you can compute this afternoon.

- The **business metric** is what the company cares about: here, the angry share, 14.73%. It moves slowly, and many things besides your model move it.
- A **proxy metric** is an easier or faster number that you expect to move with the business metric. "Proxy" means "someone who stands in for someone else". Here: **the angry share among late orders**, 62.47%. It is closer to what a warning can change. The danger of every proxy is that it can improve while the business metric does not. Example: warnings could make late customers a little calmer (the proxy improves) while the false warnings sent to orders that arrive on time make other customers worried (the business metric stays where it was).
- An **offline metric** is computed on past data, before the launch, on a **test set** (orders the model never saw while it learned): for example the accuracy next to the baseline's 93.23%, and how many late orders it catches. It is fast and free, and it is all you have before the launch. 'Look before you model' sets the exam aside; 'Precision and recall' brings better scores for a rare answer.
- An **online metric** is measured on real customers after the launch. Here: the angry share among late orders whose customers got a warning, compared with late orders whose customers did not. The fair way to compare is an **A/B test**: customers are split at random into two groups, group A gets the old way and group B the new one, and the only difference between the groups is the warning. ('The first A/B test' builds one, later in the course.)

Two more words:

- A **guardrail metric** is a number that must not get worse while you improve another one, like the guardrail along a mountain road. Here: the messages to support per order, or the share of orders canceled after a warning.
- **The feedback delay** is the time until the answer is known. Our label arrives with the delivery, a median of **10.2 days** after the purchase; the review is answered a median of **13.2 days** after the purchase. So an online metric for a warning needs weeks, not hours.

The whole ladder for the late-delivery warning:

| Level | Number | Today | When you know it |
|---|---|---|---|
| business | angry share of all reviewed orders | 14.73% | months |
| proxy | angry share among late orders | 62.47% | weeks after each order |
| online | angry share among late orders, warned against not warned (an A/B test) | not run yet | weeks after the launch |
| offline | accuracy on the exam, next to the baseline, and late orders caught | baseline 93.23%, 0 caught | minutes, before the launch |

**Why offline and online can disagree.** A model can win offline and lose online: the past may not look like the future; customers may react to the warning in ways no past order shows (some may cancel); the predictions may arrive too late for the team to act. An offline score says "the model finds the late orders in old data". Only an online test says "the warnings help". That is why both exist.

One honest limit of our project: the Olist orders are history, from 2016 to 2018. We can compute every offline number, but no real customer will ever receive our warning. The online part of this design stays a plan, and in an interview you say how you *would* measure it.

### 6. From a model's effect to the business metric

Noor will ask: "if it works, how much will my 14.73% move?" You can work it out before building anything, with a formula and clearly marked guesses:

```
angry orders avoided = reviewed late orders × share caught × drop in the angry share
```

Read it out loud: "the angry orders avoided are the number of late orders with a review, times the share of them the model catches, times how much a warning lowers their angry share".

Only the first number is measured. The other two are **assumptions**, guesses that you state out loud. Suppose the model catches half of the late orders, and suppose a warning lowers their angry share from 62.47% to 50%:

```
6,381 × 0.5 × (0.6247 − 0.50) = 6,381 × 0.5 × 0.1247 ≈ 398 angry orders avoided
new angry share = (14,533 − 398) ÷ 98,673 = 14,135 ÷ 98,673 ≈ 14.33%
```

From 14.73% to about 14.33%, under friendly assumptions. Three lessons:

1. **The lever is real but small.** Even if a warning halved the anger of every late order it caught, the late orders are only 27.4% of the angry ones.
2. **A small change needs a careful test** to be seen at all. Telling a change of 0.4 percentage points (the gap between two percentages, 14.73 − 14.33) from luck is the subject of 'Is the difference real?' and the A/B testing iterations.
3. **The guesses are the plan.** Write them down; the A/B test later replaces them with measurements. Interviewers like this kind of rough sizing: it shows you think about the business, not only about the model.

### 7. The seven steps of a design answer

An interview question such as "design a system that warns customers about late deliveries" has no single right answer. What the interviewer checks is whether you walk through the problem in a sensible order, ask the right questions, and explain your choices. Almost every good answer follows the same seven steps:

| Step | The question it answers | For the late-delivery warning |
|---|---|---|
| **1. Requirements** | Who uses the prediction, when, how many, how fast, and what does a mistake cost? | Leo's team; at the purchase or once a day; about 222 orders a day in 2018, 1,176 on the busiest day |
| **2. Metrics** | How do we know it works: business, online, offline, guardrail? | the ladder of part 5 |
| **3. Data** | Where do the examples and the labels come from, and what traps hide in them? | 96,470 delivered orders, 6.77% late; split the exam by time ('Look before you model') |
| **4. Features** | What does the model look at? Only what is known at the moment of prediction. | distance, weight, the promise; never the delivery date |
| **5. Model** | Baseline first, then the simplest model that could work, then stronger ones if the numbers ask for it | "always on time" (93.23%, 0 caught), then the first model of 'The first model, end to end' |
| **6. Serving** | How do predictions reach the people or programs that use them? | a daily batch is enough for 222 orders a day ('Online or batch?') |
| **7. Monitoring** | How do we notice when it stops working? | the label arrives 10.2 days later, so watch the inputs and the share of orders called late every day |

A **feature** is one input that the model looks at, such as the weight of the parcel. **Serving** means delivering the model's predictions to whoever uses them, either computed ahead for everything on a schedule (**batch**) or at the moment each request comes in (**online**). **Monitoring** means watching the system after the launch, so that you learn about a problem before Noor does.

How to use the steps in an interview:

- **Say the plan in one sentence first**: "I will start with requirements and metrics, then data and features, then the model, and finish with serving and monitoring." The interviewer now knows where you are going, and can steer you.
- **Spend the first minutes on steps 1 and 2.** Most weak answers jump to "I would use a neural network" in the first minute. The framing of parts 1 to 6 *is* steps 1 and 2.
- **Say every assumption out loud** ("I assume about 200 orders a day"), and ask when an answer would change the design.
- **One common way to split 45 minutes:** about 5 for requirements, 5 for metrics, 5 for data, 5 for features, 10 for the model, 5 for serving, 5 for monitoring, and 5 for the interviewer's deeper questions. This is a habit of interview preparation, not a rule: follow the interviewer.

The steps are also a page. [`interview/designs/template.md`](../../interview/designs/template.md) has one heading per step with short prompts, and [`interview/designs/late-deliveries.md`](../../interview/designs/late-deliveries.md) is the first copy, filled in with the facts of this phase. Every design review of the course adds a page in the same shape.

### Key terms

| Term | Meaning |
|---|---|
| **Problem framing** | Turning a business goal into a prediction task: the action, what is predicted for which example and when, the label, and the metrics |
| **Label** | The right answer of an example, which must be computable for past examples; choosing it is part of framing (here late = 1, on time = 0) |
| **Business metric** | The number the company itself cares about, such as the share of reviewed orders with 1 or 2 stars (14.73%) |
| **Proxy metric** | An easier or faster number expected to move with the business metric; it can improve while the business metric does not |
| **Offline metric** | A score computed on past data before the launch, on a test set the model never saw, always next to the baseline |
| **Online metric** | A number measured on real users after the launch, usually by comparing a group that gets the model with a group that does not |
| **A/B test** | Splitting users at random into two groups that differ in one thing only, and comparing a number between them |
| **Guardrail metric** | A number that must not get worse while another one is improved |
| **Feedback delay** | The time until the right answer of a prediction is known; for late deliveries, a median of 10.2 days |
| **Moment of prediction** | The point in time at which the prediction is made; only what is known then may be used as input |
| **Correlation** | Two numbers that tend to rise and fall together |
| **Causation** | One thing changing another; a correlation alone does not prove it |
| **Assumption** | A guess stated out loud, used in a plan until a measurement replaces it |
| **The seven steps of a design answer** | Requirements, metrics, data, features, model, serving, monitoring: the order in which a system design question is answered |
| **Feature** | One input that a model looks at, such as the weight of the parcel |
| **Serving** | Delivering a model's predictions to the people or programs that use them, in batches on a schedule or online for each request |
| **Monitoring** | Watching a model after its launch, to notice when it stops working |

### Common mistakes

- Starting with the model ("I would use a neural network") before saying what decision the prediction changes and how success is measured.
- Predicting the goal itself (the angry review) when nobody can act on that prediction, and the answer arrives after the harm.
- Not measuring the goal first. Without the 14.73%, nobody can say whether anything helped.
- Counting orders without a review as happy, or orders with two reviews twice.
- Reading a table only one way. "62.47% of late orders are angry" and "27.4% of angry orders are late" are both true, and they say different things.
- Taking a correlation for proof that your action will work. The tables show that late orders are angry; only an online test shows that a warning helps.
- Optimizing a proxy without a guardrail: the proxy improves, the business metric does not, or something else gets worse.
- Reporting an offline score as if it were the result. It says the model finds late orders in old data, not that customers got happier.
- Hiding assumptions inside a calculation. Say "suppose a warning lowers the angry share to 50%", so that everyone knows which number is a guess.

### Read more

- Google, [*Introduction to Machine Learning Problem Framing*](https://developers.google.com/machine-learning/problem-framing): a short free course on exactly this page's question, with checklists.
- Martin Zinkevich, [*Rules of Machine Learning*](https://developers.google.com/machine-learning/guides/rules-of-ml): 43 rules from Google's practice; rules 1 to 3 belong to this page: do not be afraid to launch without machine learning, design the metrics first, and choose machine learning when the rules written by hand have grown too complex.
- Chip Huyen, [*Designing Machine Learning Systems*](https://huyenchip.com/books/) (O'Reilly, 2022), chapter 2: business objectives, requirements and framing.
- Pedro Domingos, [*A Few Useful Things to Know About Machine Learning*](https://homes.cs.washington.edu/~pedrod/papers/cacm12.pdf) (2012), the paper of this phase: the lessons "data alone is not enough" and "correlation does not imply causation".

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The shop's **database** (PostgreSQL, in the container `orbit-postgres`) must be running with the shop loaded, as after 'Meet the data: load the shop into Postgres'. Nothing on this page changes the database: the query file switches its session to read-only first.

In a Review, what you write goes into the `interview/` folder (the place for everything you prepare for the interview itself; [its README](../../interview/README.md) says what goes where). This page adds the folder `interview/designs/`, for the one-page designs.

### 1. Measure the anger (3 min)

Open [`sql/023-from-a-business-goal-to-an-ml-task/angry_customers.sql`](../../sql/023-from-a-business-goal-to-an-ml-task/angry_customers.sql). The comment at the top lists its four steps and explains every word. Two things to notice:

- `SET default_transaction_read_only = on;` makes the session read-only: the database refuses any command that would change data, so a typing mistake cannot hurt the shop.
- The CTE `per_order` (a named step of the query, `WITH name AS (...)`) turns the reviews into one row per order, with the worst score, *before* the join. That avoids the fan-out of the 547 orders with several reviews.

Run it: **psql** (PostgreSQL's tool for SQL) inside the container reads the file from this computer:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit \
    < sql/023-from-a-business-goal-to-an-ml-task/angry_customers.sql
```

What our server printed (the whole command took 0.79 s, median of 5 runs, from 0.77 to 0.95 s):

```
SET
1. Angry orders (worst review 1 or 2 stars) per group; the last row is the whole shop
     order_group     | orders | reviewed | angry | angry_pct
---------------------+--------+----------+-------+-----------
 1 delivered on time |  89936 |    89443 |  8324 |      9.31
 2 delivered late    |   6534 |     6381 |  3986 |     62.47
 3 not delivered     |   2971 |     2849 |  2223 |     78.03
                     |  99441 |    98673 | 14533 |     14.73

2. Angry share by how early or late the parcel came (delivered orders with a review)
        delivered        | reviewed | angry_pct
-------------------------+----------+-----------
 a) 8 or more days early |    70929 |       9.0
 b) 0 to 7 days early    |    18514 |      10.4
 c) 1 day late           |      820 |      19.8
 d) 2 to 3 days late     |     1032 |      42.1
 e) 4 to 7 days late     |     1748 |      67.7
 f) 8 or more days late  |     2781 |      79.4

3. Days after the purchase (medians): the promise, the delivery, the answered review
 promised_days | delivered_after_days
---------------+----------------------
          24.0 |                 10.2

 review_answered_after_days
----------------------------
                       13.2

4. The size of the job: orders per day in 2018, and the busiest day
 orders | days | per_day
--------+------+---------
  53991 |  243 |     222

 busiest_day | orders
-------------+--------
 2017-11-24  |   1176
```

Check three things against the theory:

- **The row "delivered late" has 6,534 orders**, the same count as the label of 'The first prediction'. The two pieces of code were written separately and agree.
- **The empty group in the last row of table 1 is the total**, added by `ROLLUP` (a part of `GROUP BY` that adds one row with the total of all groups). 99,441 orders, of which 98,673 have a review: 768 have none, and they are left out of the share, not counted as happy.
- **The busiest day, 24 November 2017, was Black Friday**, a day of big discounts: more than five times the usual 222 orders. A design must survive that day, not the average one.

### 2. Read the template and the worked example (2 min)

Open [`interview/designs/template.md`](../../interview/designs/template.md). It has a heading for the goal and one for each of the seven steps, with prompts in *italics*. It is the shape of every design you will prepare in this course: copy it for each new system.

Then open [`interview/designs/late-deliveries.md`](../../interview/designs/late-deliveries.md), the first copy. The lines in plain text are filled in with facts, each with its source: a page of the course, or *(query)* for the numbers you have just measured. The lines in *italics* are yours. Some can be filled now; the others name the iteration after which you can fill them (for example the features and the model, after 'The first model, end to end').

### 3. Fill in your part (4 min)

In `interview/designs/late-deliveries.md`, replace these italic lines with your own words. Short notes are enough; mark your own guesses *assumed*.

1. **Requirements, "When"**: the question you would ask Leo to decide between a prediction at the purchase and a daily list.
2. **Requirements, "What a mistake costs"**: which mistake you think hurts more, a missed late order or a false warning, and why. Write it as *assumed* until Leo answers.
3. **Metrics, "Proxy metric"**: one way the angry share among late orders could improve while the business metric does not (part 5 has one example; find another).
4. **Metrics, "Guardrail metric"**: the number that must not get worse because of the warnings.
5. **Risks, "Promises that are too long"**: in two sentences, what framing B (honest promises) would gain and what it would risk.

If a minute is left, answer the first of the **Questions they may ask**: "Why not predict the angry review directly?"

### 4. Say it out loud (1 min)

Start a timer on your phone and answer Noor in 60 seconds, from your page: the goal as a number (14.73%), the action, the prediction and its label, the three numbers that show whether it worked, and the honest limit (late orders are 27.4% of the angry ones). If you ran over, cut the sentence you needed least.

### What you built

- [`sql/023-from-a-business-goal-to-an-ml-task/angry_customers.sql`](../../sql/023-from-a-business-goal-to-an-ml-task/angry_customers.sql): the business metric (14.73% of reviewed orders angry), its link with late deliveries (62.47% against 9.31%), the feedback delay (10.2 and 13.2 days) and the size of the job (222 orders a day), in one read-only file
- [`interview/designs/template.md`](../../interview/designs/template.md): a one-page template for the seven steps of a design answer, for every design of the course
- [`interview/designs/late-deliveries.md`](../../interview/designs/late-deliveries.md): your first design, filled in with the facts of this phase, and with your own notes on requirements, metrics and risks
- The framing of the late-delivery model: warn the customers whose order will be late; predict at the purchase; label "late" from 'The first prediction'; business metric 14.73%, proxy 62.47%, offline baseline 93.23%

**For the product:** nothing new in the code. The late-delivery model now has a reason and a scale: it serves Leo's warnings, it can touch at most the 27.4% of angry orders that were late, and its success is judged in the end by the angry share, not by its accuracy.

## Quiz after

These questions are about what you measured and wrote. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: an **angry** order is one whose review gave 1 or 2 stars (its worst review, if it has several); **late** means delivered on a later day than the promised day; the **business metric** is the number the company cares about; a **proxy metric** is an easier number expected to move with it; an **offline metric** is computed on past data before the launch, an **online metric** on real customers after it.

**1.** Noor asks for "fewer angry customers". Why can't a model learn that directly?

- A. Because there is too little data about customers
- B. Because models only work on numbers, and "angry" is a word
- C. A model learns to predict a label for each example from past examples with known answers; "fewer angry customers" is a wish about the whole company, so it must be framed first: an action, a prediction for each order at a moment, a label, and numbers that show whether it worked
- D. Because it would need a graphics card

**Your answer:**

**2.** Of the delivered orders with a review, which statement matches what the query measured?

- A. 62.47% of the late orders were angry, against 9.31% of the orders on time: a late order ends angry about 6.7 times as often
- B. Late and on-time orders were angry equally often
- C. 62.47% of the angry orders were late
- D. 9.31% of the late orders were angry

**Your answer:**

**3.** Of the 14,533 angry orders in the whole shop, 3,986 were delivered late. What does that tell Noor?

- A. Late deliveries cause almost all the anger
- B. Late deliveries are a strong lever but a limited one: they are about 27.4% of the angry orders, so even a perfect answer to lateness leaves about three angry orders in four
- C. Lateness has nothing to do with anger
- D. The query must be wrong, because it disagrees with the 62.47%

**Your answer:**

**4.** Which of these is an online metric for the late-delivery warning?

- A. The accuracy of the model on the newest orders of the database, next to 93.23%
- B. The number of late orders the model catches on the exam
- C. The 62.47% computed today from the orders of 2016 to 2018
- D. The angry share among late orders whose customers got a warning, compared with late orders whose customers did not, measured on real customers after the launch

**Your answer:**

**5.** The angry share among late orders is used as a proxy metric for Noor's business metric. Which statement is right?

- A. A proxy metric is always the same number as the business metric
- B. A proxy metric is measured only before the launch
- C. It is an easier, closer number expected to move with the business metric, and it can improve while the business metric does not: warned late customers may get calmer while false warnings worry customers whose orders were on time
- D. A proxy metric is the score of the baseline

**Your answer:**

**6.** Why does the page choose "will this order arrive late?" at the purchase, and not "will this customer give 1 or 2 stars?"

- A. Because the angry review cannot be computed from the database
- B. The lateness prediction comes before the harm and has an action (Leo's warning); the review comes about 13 days after the purchase, after the harm, and 57% of angry orders have causes that a warning about delivery cannot touch, so nobody would know what to do with it
- C. Because predicting reviews is illegal
- D. Because late deliveries cause all angry reviews

**Your answer:**

**7.** 768 orders have no review. How does the query treat them in the angry share?

- A. As happy customers, because they did not complain
- B. As angry customers, because they did not bother to answer
- C. The query stops with an error when a review is missing
- D. As unknown: after the LEFT JOIN their review columns are NULL, `count(p.order_id)` skips them, and they stay out of the reviewed orders that the share is divided by

**Your answer:**

**8.** In which order do the seven steps of a design answer go?

- A. Model, features, data, metrics, requirements, serving, monitoring
- B. Requirements, metrics, data, features, model, serving, monitoring
- C. Data, model, metrics, monitoring, requirements, features, serving
- D. Serving, monitoring, model, data, features, requirements, metrics

**Your answer:**

**9.** The angry share climbs with the days late: 19.8% at one day late, 79.4% at eight or more. Does this prove that warning late customers will make them less angry?

- A. No. It shows a strong link, and makes it very likely that lateness drives the anger, but whether a *warning* lowers it is a different question; only an online test that compares warned and not-warned customers can show it
- B. Yes: a strong correlation always proves the effect of any action
- C. Yes, because the numbers come from real orders
- D. No, because the link is too weak to mean anything

**Your answer:**

**10.** Why does an online test of the warning need weeks, not hours?

- A. Because the database answers slowly
- B. Because the model needs weeks to make one prediction
- C. Because an A/B test must always run for exactly one month
- D. The answers arrive late: the delivery comes a median of 10.2 days after the purchase and the review a median of 13.2 days, so the effect of a warning given today is known only weeks later (the feedback delay)

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes (start a timer), then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Problem framing:** turning a business goal into a prediction task: an action, a prediction for each example at a moment, a label, and metrics.
- **Business metric:** the number the company cares about; a **proxy metric** is an easier number expected to move with it.
- **Offline metric:** a score on past data before the launch; **online metric:** a number measured on real users after it, usually in an **A/B test** (two random groups that differ in one thing).
- **The seven steps:** requirements, metrics, data, features, model, serving, monitoring.

### Machine learning design

**1. How do you turn a business goal into a machine learning problem?**

*Think of the action that will change, the prediction for each example at a moment, the label, the ladder of metrics, and the baseline. Use "fewer angry customers" as your example, with its numbers.*

**2. Walk me through how you approach a machine learning system design question.**

*The seven steps, the one-sentence plan at the start, the minutes on requirements and metrics before any model, and assumptions said out loud.*

**3. What is the difference between offline and online metrics, and when can they disagree?**

*An exam on old orders against real customers after the launch; reasons a model can win one and lose the other.*

**4. What is a proxy metric? Give an example, and say what can go wrong with it.**

*The angry share among late orders against the angry share of the whole shop; a proxy that improves while the goal does not; guardrails.*

**5. Your model got better offline, but the business metric did not move. What could be the reasons?**

*Think of the share of the problem the model can touch (27.4%), the action that follows the prediction, the timing, the size of the effect, and the test.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| ML 394 | Give a framework for a machine learning system design answer: requirements, metrics, data, features, model, serving, monitoring. | [Interview question 2](#answers-interview-questions), [Theory, part 7](#7-the-seven-steps-of-a-design-answer) and the template [`interview/designs/template.md`](../../interview/designs/template.md) |
| ML 395 | Turn a business goal into a machine learning task, and choose a proxy metric. | [Interview questions 1 and 4](#answers-interview-questions), [Theory, parts 1 to 6](#1-a-goal-is-not-a-task) and [Practice, step 3](#3-fill-in-your-part-4-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 023 | [From a business goal to an ML task](phase-02-first-model/023-from-a-business-goal-to-an-ml-task.md) | Review | 6/10 | 9/10 | 2027-01-18 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 1 of the practice (put the next free number in the first column). It is the link that the whole late-delivery model rests on:

```
| N | 023 · From a business goal to an ML task | Share of reviewed orders with 1 or 2 stars: late deliveries against deliveries on time (whole shop: 14.73%) | late: 62.47% (3,986 of 6,381) | on time: 9.31% (8,324 of 89,443); late orders are 27.4% of all angry orders | `docker exec -i orbit-postgres psql -U orbit -d orbit < sql/023-from-a-business-goal-to-an-ml-task/angry_customers.sql` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes the new folder `interview/designs/` with your notes:

```bash
git status
git add -A
git commit -m "Iteration 023: from a business goal to an ML task, first design page"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'The first prediction', theory parts 4 and 5. "Every order arrives on time" scores 93.23% and catches 0 late orders, so a model at 92% is below the do-nothing bar. A score for the late-delivery model is always read next to the baseline and next to the number of late orders caught. This page adds a third question: does catching them change the business metric?
*Why not the others:* B: 92% is worse than not looking at the orders at all. C: accuracy is the share of all orders predicted right, mostly on-time orders; it says nothing direct about the late ones. D: accuracy can be computed for any yes/no prediction; it is only misleading here.

**2. C.** Taught in 'The first prediction', theory part 2. The model may use only what is known at the moment of the prediction. The delivery date is used to make the label, and at the purchase it does not exist yet; using it would be leakage ('Leakage: when the answer hides in the data', later). This page calls that point in time the moment of prediction.
*Why not the others:* A: the delivery date *is* the answer; a model that reads it scores perfectly on old data and cannot work on a new order. B: some columns of the row (the delivery and carrier dates) are filled in only after the purchase. D: the label is what the model must predict, not an input.

**3. B.** Taught in 'The first prediction', theory part 3 (the table of baselines). A simple rule is one rule a person would write, or what the business does today, such as "late if the promise is less than a week away". This page asks the same question in its framing: what does the simplest rule already achieve?
*Why not the others:* A: that is the most common answer (the majority class baseline). C: that is the random guess. D: that is a model, the thing a baseline is compared with.

**4. D.** Taught in 'Joins and their traps', theory parts 4 and 5. A join returns one row per matching pair, so an order with two reviews appears twice and is counted twice. Aggregate the reviews to the grain "one order" (what one row stands for) first; this page's query does it with the CTE `per_order` and the worst score of each order.
*Why not the others:* A: 547 orders have two or three reviews. B: an inner join keeps both rows of such an order; it drops only orders with no review. C: joining on columns with the same name is ordinary; `USING (order_id)` is made for it.

**5. D.** Taught in 'NULL: the value that is not there', theory part 4. COALESCE fills a hole with a value, which is right only when the hole really means that value (no items means a revenue of 0). A missing review means "we do not know", so filling in 5 makes the shop look happier than anyone knows. This page leaves the 768 orders without a review out of the share instead.
*Why not the others:* A: silent customers are not known to be happy; some never came back. B: COALESCE works on any type. C: the share changes: 646 delivered orders would be added as five-star reviews.

**6. B.** Taught in 'Drill: count things with Python', theory part 1. Each answer changes the code: health checks do or do not count, ties need a rule, a file that does not fit into memory needs reading line by line. The first step of a design answer, requirements, is the same habit at the size of a whole system.
*Why not the others:* A: the questions are short and each one has a purpose. C: an interviewer accepts code without questions; it is just often wrong for the real task. D: the language is usually fixed before the task.

**7. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 2. The Olist dataset holds about 100,000 real orders of a Brazilian marketplace from 2016 to 2018, made anonymous, published on Kaggle (a website of public datasets) under the license CC BY-NC-SA 4.0. For this page it matters in one way: the data is history, so every offline number can be computed, but no online test can be run on it.
*Why not the others:* B: the orders are real; only a few side tables of later pages (the made-up category tree) are invented, and they say so. C: the data ends in 2018 and nothing new arrives. D: the marketplace, the cities and the currency (reais) are Brazilian.

**8. C.** Taught in 'The first prediction', theory part 2. 6,534 of the 96,470 orders, 6.77%. This page's query counts the same 6,534 in the row "delivered late", written separately, and the two counts agree.
*Why not the others:* A: 440 is the number of late orders the random guess caught. B: 1,292 is the number of orders that arrived on the promised day itself, the difference between the two ways of comparing. D: 7,826 is the count when the dates are compared by the minute, the trap the label avoids.

**9. A.** Taught in 'Prompting techniques', theory part 3. A model tested on an example it was shown gets a free right answer, so the score lies: leakage. The same idea returns on this page at the size of a system: the offline metric must be computed on orders the model never saw, and with inputs known at the moment of prediction.
*Why not the others:* B: three examples fit easily. C: the model answers questions it has seen; that is the problem. D: they make the score look *better*, falsely.

**10. B.** Taught in 'Prompting techniques', theory part 5. "Right" alone hides two things the product needs: a reply a program can read (format) and a cost in time and tokens. `chain_of_thought` got 16 right against 13 for `clear`, but took 140.8 s against 5.4 s for the 20 questions, about 26 times longer. This page makes the same point with the ladder of metrics and the guardrail: one number never tells the whole story.
*Why not the others:* A: it can, and it was computed. C: `zero_shot` got 14 decisions right but only 4 in the right format. D: time is one of the scores, not the only one.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** A model learns a rule from examples with known answers and gives an answer for each new example. "Fewer angry customers" is a goal for the company, not an answer about one example. Problem framing turns it into an action (Leo's warning), a prediction for each order at the purchase ("will it be late?"), a label (late on the day), and numbers (business 14.73%, proxy 62.47%, offline baseline 93.23%).
*Why not the others:* A: the shop has about 100,000 orders and 99,224 reviews. B: words can be turned into numbers (1 = angry, 0 = not); the problem is that the goal is not about one example. D: the hardware has nothing to do with framing; this whole page needs no graphics card.

**2. A.** Among late orders with a review, 3,986 ÷ 6,381 = 62.47% were angry; among orders on time, 8,324 ÷ 89,443 = 9.31%. 62.47 ÷ 9.31 ≈ 6.7.
*Why not the others:* B: the gap is huge. C: that reads the table the wrong way round: of the angry orders, 27.4% were late. D: 9.31% is the share among orders on time.

**3. B.** 3,986 ÷ 14,533 = 27.4%. A late order is very likely to be angry, but most angry orders are not late: 57.3% arrived on time and 15.3% never arrived. Both readings are true, and Noor needs both.
*Why not the others:* A: three angry orders in four have other causes. C: a late order is 6.7 times as likely to be angry. D: 62.47% and 27.4% answer different questions (of the late, how many angry; of the angry, how many late), so they do not disagree.

**4. D.** An online metric is measured on real customers after the launch. Comparing warned with not-warned late customers, picked at random (an A/B test), is the only way to see the effect of the warning itself.
*Why not the others:* A and B: those are offline metrics, computed on past data before the launch. C: 62.47% is today's value of the proxy, measured on history, not a measurement of the warning.

**5. C.** A proxy stands in for the business metric because it is easier, faster or closer to what the model can change. Its risk: it can improve while the business metric does not, for example when the warnings calm late customers but worry customers whose orders were fine. A guardrail metric watches for that.
*Why not the others:* A: if it were the same number, it would not be a proxy. B: a proxy can be measured after the launch too; the angry share among late orders is. D: the baseline's score is an offline number for the model.

**6. B.** A useful prediction comes before the harm and leads to an action. Lateness predicted at the purchase gives Leo days to warn. The review comes about 13 days after the purchase (median), and 57% of angry orders arrived on time, for reasons a delivery warning cannot fix; "this customer will be angry" tells nobody what to do.
*Why not the others:* A: the query computes it easily; it is a possible label, only not a useful one. C: nothing forbids it. D: late orders are only 27.4% of the angry ones.

**7. D.** The LEFT JOIN keeps every order and puts NULL in the columns of `per_order` when there is no review. `count(column)` skips NULLs, so `count(p.order_id)` counts only reviewed orders, and the share is angry ÷ reviewed. The 768 orders are "unknown", not "happy".
*Why not the others:* A and B: both invent an answer that nobody knows. C: a LEFT JOIN with no match is normal; it gives NULLs, not an error.

**8. B.** Requirements, metrics, data, features, model, serving, monitoring. The order goes from why and for whom, through how to measure and what to learn from, to the model, and then to running it and watching it.
*Why not the others:* A: starts with the model, the most common mistake in design rounds. C and D: mixed orders; you cannot choose features before you know the data, or a model before you know the metric.

**9. A.** The climb from 19.8% to 79.4% is a strong correlation, and makes it very likely that lateness drives the anger. But the plan is to *warn*, not to deliver faster, and nothing in the old orders shows what a warning does. An online test that compares warned and not-warned late customers answers that.
*Why not the others:* B: a correlation never proves the effect of a new action; ice cream and sunburn rise together. C: real data shows what happened, not what would happen after a change. D: the link is very strong; the problem is that it answers another question.

**10. D.** The feedback delay: the label (the delivery) arrives a median of 10.2 days after the purchase, and the review a median of 13.2 days. A warning sent today shows its effect on reviews only weeks later, and enough orders must pass through both groups.
*Why not the others:* A: the queries take less than a second. B: a prediction for one order takes a moment. C: there is no fixed length; it depends on the delay and on how many orders are needed to see the difference.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you turn a business goal into a machine learning problem?

- **Clarify and measure the goal.** "Fewer angry customers" becomes a **business metric**: the share of reviewed orders with 1 or 2 stars, 14.73% on Olist (worst review per order; orders without a review excluded, not counted as happy).
- **Find where the metric comes from, and size the opportunity.** Late orders are angry 62.47% of the time against 9.31% on time, about 6.7×, and the rate grows with days late (19.8% at one day, 79.4% at eight or more). But late orders are only 27.4% of angry orders: a strong, limited lever.
- **Pick the decision the model will change.** Proactive outreach by support before the promised date. No action, no model.
- **Frame the prediction:** for each order, at purchase time (the **moment of prediction**), predict P(delivered after the promised day), read "the probability that the order arrives after the promised day". **Binary classification** (two classes); label from delivered orders only, compared by calendar day; inputs restricted to what is known at purchase, to avoid **leakage**.
- **Define the metric ladder:** business (angry share), **proxy** (angry share among late orders, 62.47%), **online** (angry share of warned against not-warned late orders in an **A/B test**), **offline** (accuracy against the majority baseline of 93.23%, recall of late orders), plus **guardrails** (support contacts, cancellations after a warning).
- **Check that ML beats the alternatives:** a **heuristic** (a rule of thumb written by hand: different states, long promise) or a non-ML fix (honest promises: median promise 24 days against a median delivery of 10.2) may get most of the value.
- **Size it with stated assumptions:** catching half the late orders and cutting their angry rate to 50% would move 14.73% to about 14.33%. Small, so it needs a test with enough orders to tell the effect from luck (a **well-powered** test); that is part of the answer.

#### 2. Walk me through how you approach a machine learning system design question.

- **State the plan first:** requirements, metrics, data, features, model, serving, monitoring. Then follow it, and let the interviewer steer.
- **Requirements:** users and the decision; the moment of prediction; scale (Olist: about 222 orders a day, 1,176 on Black Friday) and **latency** (how long one prediction may take); the cost of each error type; constraints (privacy, explainability, budget).
- **Metrics:** business, online, offline and guardrail, and how the offline one relates to the online one.
- **Data:** sources, the label definition and its delay (10.2 days for delivery), **class balance** (how rare the interesting answer is: 6.77% late), a split by time, traps (fan-out of the 547 orders with several reviews, missing values, leakage).
- **Features:** grouped by source (order, seller, customer, geography, time), only what is available at prediction time, and computed the same way in training and in serving (otherwise **training-serving skew**: the model sees different numbers live than it learned from).
- **Model:** baseline first, then a simple, explainable model (**logistic regression**, which gives a probability), then **gradient-boosted trees** (many small decision trees, each one fixing the mistakes of the ones before) if the gain justifies the cost; the **threshold** (the probability above which an order is called late) tied to the cost of errors.
- **Serving:** batch against online, by latency needs (a daily batch is enough here), where predictions are stored and who consumes them.
- **Monitoring:** **input drift** (inputs that stop looking like the training data) and the share of orders called late, daily, because labels arrive late; label-based quality once known, business metric, retraining triggers, alerts and a fallback (the rule or the baseline).
- **Time:** front-load requirements and metrics (about 10 of 45 minutes), say assumptions aloud, and leave room for deep dives.

#### 3. What is the difference between offline and online metrics, and when can they disagree?

- **Offline metrics** are computed on historical, held-out data before deployment: accuracy, **precision** (of the orders flagged late, how many were) and **recall** (of the late orders, how many were flagged), **AUC** (one number for how well the model ranks late orders above on-time ones) and **log loss** (how far the predicted probabilities are from the truth). Cheap, fast, repeatable, and they decide whether a model may be released at all.
- **Online metrics** are measured on live traffic after deployment, ideally in an **A/B test** with groups picked at random: here, the angry share of warned against not-warned late customers, or contact rate, conversion, revenue.
- **Why they disagree:**
  - The proxy gap: the offline target (lateness) is not the business outcome (anger); catching late orders does not guarantee calmer customers.
  - The **intervention effect:** the action changes behavior that history never shows (a warning may cause cancellations).
  - **Distribution shift** (the data of today no longer looks like the data the model learned from): the test set is from the past; seasons, sellers and carriers change.
  - **Training-serving skew:** inputs computed differently live than in training.
  - Latency or timing: the prediction arrives too late to act.
  - **Feedback loops** (the model's own actions change the data it later learns from) and the delay before the label arrives (here 10 to 13 days).
- **Practice:** use offline metrics to select candidates, online metrics to decide; keep guardrails; check that offline gains correlate with online wins over time.

#### 4. What is a proxy metric? Give an example, and say what can go wrong with it.

- A **proxy metric** is a measurable stand-in for the true objective, chosen because it is faster, less noisy, or closer to what the system can influence. The true objective (long-term satisfaction, retention) is slow and affected by many things.
- **Example:** the true goal is fewer dissatisfied customers (14.73% of reviewed orders with 1 or 2 stars); the proxy for the late-delivery warning is the angry share among late orders (62.47%). For a feed: watch time as a proxy for satisfaction; for search: clicks as a proxy for relevance.
- **What goes wrong:** **Goodhart's law** (named after the economist Charles Goodhart): when a measure becomes a target, it stops being a good measure. The proxy improves while the goal does not, or worsens elsewhere: warnings calm late customers but alarm on-time ones; clickbait raises clicks and lowers satisfaction. Or the proxy moves for the wrong reason: if promises get longer, fewer orders are late and the remaining late ones are the worst, so the angry share among late orders can rise while the shop has fewer angry customers overall.
- **Mitigation:** validate that the proxy moves with the true metric (historically and in experiments), pair it with **guardrail metrics**, and review the true metric periodically.

#### 5. Your model got better offline, but the business metric did not move. What could be the reasons?

- **The lever is small:** the model can only touch part of the metric. Late orders are 27.4% of angry orders; even a big gain on them moves the total a little (our sizing: about 0.4 percentage points under friendly assumptions).
- **The action does not work:** better predictions of lateness do not help if the warning does not reduce anger. The prediction was right; the intervention was not.
- **Offline-online gap:** distribution shift (today's orders no longer look like the training data), training-serving skew (inputs computed differently live), a threshold set for the offline metric rather than for the cost of errors, predictions arriving too late to act.
- **Side effects:** false positives (warnings to on-time orders) cancel out the gains; a guardrail would show it.
- **Measurement:** the test was too short for the feedback delay (reviews come about 13 days after purchase), too small to detect a small effect, or the groups were not picked at random.
- **The offline gain was not real:** leakage (the answer hiding in an input), a test set that was not split by time, or a test set too small to trust.
- **What to do:** check each in turn, starting with how much of the metric the model can touch and whether the action has a measured effect.

---

<!-- nav:start -->
**Previous:** [022 · The first model, end to end](022-the-first-model-end-to-end.md) · **Next:** [024 · How fast is your code?](024-how-fast-is-your-code.md) · [Phase 02: One model, end to end](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant answers from the handbook and shows where it found the answer.* (The whole RAG pipeline, in 9 iterations)
<!-- nav:end -->
