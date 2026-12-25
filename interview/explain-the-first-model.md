# Explaining the first model to someone who has never programmed

Started in iteration 027, *Review: the whole loop, small*. Interviews ask for this as "explain your model to a non-technical stakeholder" (a **stakeholder** is a person who is affected by a system, or decides about it, without building it: a manager, someone from support or finance). The listener here is Leo's support team: they will call the customers on the model's list, and none of them has ever written code.

The rules are the ones from [`explain-a-language-model.md`](explain-a-language-model.md), with one more for a model that gives a result: say what they should **do** with it.

1. Start with what it does for them, not with how it is built.
2. One everyday picture, kept to the end.
3. Every word of jargon swapped for everyday words.
4. One real number, in their units (calls, customers, days).
5. What it cannot do, and what we do about that.
6. About one minute, 120 to 180 words. Then ask whether it made sense.

## Who is listening

_One real person who has never programmed, and what they do all day. Write it in one line. You explain to that person, not to an interviewer._

## My explanation

**Budget: 120 to 180 words.** Four parts, one or two sentences each:

1. What it does for them (the list each morning, who goes on top).
2. How it learned to do it (old orders whose ending we know).
3. How good it is, as one number in their units, next to picking at random.
4. What it cannot do, and what they should do about that.

_Write here._

## My analogy

_One everyday picture you keep from the first sentence to the last. Ideas: the nurse at a hospital entrance who sends the most urgent patients in first without knowing who is really ill; a weather forecast that says "30% chance of rain". Check that every sentence of your explanation still fits the picture._

## My number

_One number from our own runs, said in everyday words. Facts measured in phase 02 (each on the page named after it):_

- 96,470 delivered orders with a known delivery day; 6,534 of them late, about one in fifteen ('The first prediction').
- Doing nothing ("every order arrives on time") is right 93.23% of the time and finds no late order at all ('The first prediction').
- The exam: the 18,603 orders bought from 1 June 2018 on, never shown to the model while it learned; 672 of them late, 3.61% ('Look before you model').
- Leo's team can call about one customer in twenty. Among the 930 exam orders the model puts on top (5%), 76 were late; picking 930 at random finds about 34 ('The first model, end to end'). In everyday words: about 8 calls in 100 reach a customer whose parcel will really be late, against about 4 in 100 at random.
- What it misses: 596 of the 672 late exam orders are not on the list, and 854 of the 930 calls go to orders that arrive on time ('The first model, end to end').
- Its "chances" are too high in calm months: on the exam they average 8.96%, while 3.61% of the orders were late ('The first model, end to end').
- Why it matters: 62.47% of late orders with a review gave 1 or 2 stars, against 9.31% of the orders on time ('From a business goal to an ML task').

## Checklist

Tick each box after you have said the explanation out loud.

- [ ] No jargon: no "model", "logistic regression", "feature", "threshold", "probability" or "training" without everyday words in their place.
- [ ] One picture, kept to the end.
- [ ] One number from our own runs, in their units, next to picking at random.
- [ ] It says what it cannot do (it misses most late orders; its chances are rough).
- [ ] It says what they should do with the list.
- [ ] 180 words or fewer, about one minute out loud (time it).
- [ ] It ends with a question to them.

## Questions they may ask back

Write a short, plain answer to each. The page in brackets has the facts.

- "How does it know which orders will be late?" _('The first model, end to end': distance, weight, promised days)_
- "Why does it put orders on the list that then arrive on time?" _('The first model, end to end', the riskiest 5%)_
- "Is 30% for my customer's order a promise?" _('The first model, end to end', the average probability on the exam)_
- "Will it get better?" _(the stronger models and the calibration of later phases)_

## Versions

| Date | Words | Seconds out loud | What I changed |
|---|---|---|---|
| | | | |
