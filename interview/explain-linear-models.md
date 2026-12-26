# Explaining why a straight line is often enough

Started in iteration 080, *Review: linear models*. Interviews ask for this in two forms: "when would you choose a linear model over something more powerful?" from an engineer, and "why don't we use AI for this?" from a manager. This file is the second form: you explain the choice to a **decision-maker** (a person who approves money and plans without building the models, here Noor, Orbit's chief executive). The engineer's version, with the technical words, is the model answer to interview question 1 of the iteration page.

The rules are the ones from [`explain-the-first-model.md`](explain-the-first-model.md), with one more for a choice between two options: say **what would change your mind**.

1. Start with what the simple model does for them, not with how it is built.
2. One everyday picture, kept to the end.
3. Every word of jargon swapped for everyday words.
4. One or two real numbers, in their units (days, calls, money, minutes).
5. What it cannot do, and when a bigger model would be worth paying for.
6. About one minute, 120 to 180 words. Then ask whether it made sense.

## Who is listening

_One real person who decides about money or plans and has never built a model, and what they worry about. Write it in one line. You explain to that person, not to an interviewer._

## My explanation

**Budget: 120 to 180 words.** Four parts, one or two sentences each:

1. What our straight lines do today (a delivery estimate for every order, the morning list of risky orders), and how cheap they are.
2. What a straight line gives that a bigger model does not: a reason anyone can read, steady answers from little data, speed, and a yardstick every bigger model must beat.
3. What it cannot do: bends and combinations it is not told about, and words or photos.
4. What would make a bigger model worth it, and how we would decide: the same exam, a measured gain, a price.

_Write here._

## My analogy

_One everyday picture you keep from the first sentence to the last. Ideas: a family car against a racing car (cheap, reliable, anyone can drive and repair it; the racing car wins only on the right track and needs a team); a recipe card against a chef's instinct (anyone can follow and check the card; the chef may cook better but cannot always say why). Check that every sentence of your explanation still fits the picture._

## My numbers

_One or two numbers from our own runs, said in everyday words. Facts measured in phase 07 (each on the page named after it) and phase 02:_

- The delivery-time line: about 9 days to start, plus about 6.7 days per 1,000 km and 0.14 days per kg. On orders it had never seen, its typical error was 6.98 days, against 7.58 days for always saying the average ('Linear regression in one formula').
- Learning it from 77,453 orders took about 1 millisecond ('Linear regression in one formula').
- Adding the days the shop already promises made the typical error 6.43 days ('Linear regression in one formula'); learning only from the last month, because parcels got faster, made it 6.02 days ('What a straight line assumes'). The biggest gain came from fresh data, not from a cleverer formula.
- A date that holds for nine parcels out of ten: the P90 line held for 90.0% of the orders it learned from and 98.1% of the newer ones, too careful because the newer months were faster ('Losses: how a model is punished').
- The late-delivery list: each extra 100 km raises the odds of a late parcel by about 9% (× 1.088), for orders with the same weight and promise ('What the weights mean'). A sentence like this is what a bigger model cannot give in one line.
- Among the 930 orders the list puts on top (5% of the exam), 76 were late; picking 930 at random finds about 34 ('The first model, end to end', rebuilt by hand in 'Logistic regression by hand').
- With only 30 orders to learn from, a line with a price on large weights made its typical error 7.68 days, while the plain line made 8.72, worse than always saying the average (8.33) ('Regularization: L1 and L2'). Small data favour simple, careful models.
- Where straight lines are weak: guessing a product's category from its size and weight alone was right 29.76% of the time, against 14.54% for always guessing the most common category ('Many classes: softmax'). The category lives in the words and the photos, which a bigger model can read.

## Checklist

Tick each box after you have said the explanation out loud.

- [ ] No jargon: no "linear regression", "logistic", "coefficient", "regularization", "feature" or "overfitting" without everyday words in their place.
- [ ] One picture, kept to the end.
- [ ] One or two numbers from our own runs, in their units.
- [ ] It says what the simple model cannot do.
- [ ] It says what would make a bigger model worth paying for, and how the choice will be measured.
- [ ] 180 words or fewer, about one minute out loud (time it).
- [ ] It ends with a question to them.

## Questions they may ask back

Write a short, plain answer to each. The page in brackets has the facts.

- "A vendor says their model is more accurate. Should we buy it?" _(the same exam, the same score, a baseline and an honest range: 'Review: linear models', theory part 5; 'Is the difference real?')_
- "Why is the delivery date so careful?" _('Losses: how a model is punished': the P90 line and the faster newer months)_
- "Can we trust 'each extra 100 km raises the odds by 9%'?" _('What the weights mean': with the other inputs held fixed; uses, not causes)_
- "When will we need something bigger?" _(curved effects and combinations, words and photos: 'Review: linear models', theory part 5, and the phase 'Trees, forests and boosting')_

## Versions

| Date | Words | Seconds out loud | What I changed |
|---|---|---|---|
| | | | |
